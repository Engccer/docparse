"""hwpx_enrich.assign_pages 회귀 테스트(PDF 없이 쪽 텍스트를 흉내 낸다).

불변식: 1차 정렬(LIS)은 쪽이 문서 순서대로 비감소, 2차 정렬(빈 쪽 채우기)은 1차가 건너뛴 쪽만 채우며 그 순서를 깨지 않는다.
"""
import importlib.util
import json
import pathlib
import re
import zipfile

import pytest

spec = importlib.util.spec_from_file_location("hwpx_enrich", pathlib.Path(__file__).resolve().parents[1] / "scripts" / "hwpx_enrich.py")
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)


def page(n, text):
    return {"pdf": n, "printed": n, "key": re.sub(r"[\W_]+", "", text)}


def printed(result, pages):
    return [pages[r]["printed"] if r is not None else None for r in result]


def test_first_pass_monotonic_and_gap_fill_uses_only_skipped_pages():
    lines = [
        "첫째 쪽에만 있는 긴 문장입니다 하나둘셋넷다섯여섯",   # 1쪽(16자 키로 1차 정렬)
        "| 둘째쪽 표의 첫 칸 내용이 길게 이어지는 문장 | 다른 칸 |",  # 2쪽: 표라 -layout에서 칸이 섞여 1차 키(16자 연속)가 안 잡힌다고 가정
        "셋째 쪽에만 있는 긴 문장입니다 가나다라마바사아",   # 3쪽
    ]
    pages = [
        page(1, "첫째 쪽에만 있는 긴 문장입니다 하나둘셋넷다섯여섯 바닥글"),
        page(2, "섞인 칸 둘째쪽 표의 첫 칸 내용 다른 칸 바닥글"),
        page(3, "셋째 쪽에만 있는 긴 문장입니다 가나다라마바사아 바닥글"),
    ]
    # 2쪽 키를 일부러 1차 키(16자 연속)와 어긋나게: 8자 조각은 이어지되 16자 연속은 끊기게 다른 칸 글자를 끼운다
    k = re.sub(r"[\W_]+", "", "둘째쪽 표의 첫 칸 내용이 길게 이어지는 문장")
    pages[1]["key"] = k[:8] + "섞임" + k[8:16] + "섞임" + k[16:] + "바닥글"
    report = {}
    result = printed(E.assign_pages(lines, pages, report), pages)
    assert result == [1, 2, 3], result
    assert report["pages"]["gap_filled"] == 1
    assigned = [r for r in result if r is not None]
    assert assigned == sorted(assigned)


def test_gap_fill_skips_when_chunks_also_match_neighbor_pages():
    lines = [
        "첫째 쪽에만 있는 긴 문장입니다 하나둘셋넷다섯여섯",
        "| 공통 문구 장애인교원 지원 내용 | 칸 |",  # 앞 쪽에도 같은 조각이 있으면 창 안으로 끌어오지 않는다
        "셋째 쪽에만 있는 긴 문장입니다 가나다라마바사아",
    ]
    common = "공통 문구 장애인교원 지원 내용"
    pages = [
        page(1, "첫째 쪽에만 있는 긴 문장입니다 하나둘셋넷다섯여섯 " + common),
        page(2, "다른 " + common[:9] + " 섞임 " + common[9:]),
        page(3, "셋째 쪽에만 있는 긴 문장입니다 가나다라마바사아"),
    ]
    report = {}
    result = printed(E.assign_pages(lines, pages, report), pages)
    assert result[0] == 1 and result[2] == 3
    assert report["pages"]["gap_filled"] == 0


def test_heading_seen_on_more_than_three_pages_is_not_a_locator():
    lines = ["부록 신청 서식 제목", "본문 문장이 충분히 길어서 키가 됩니다 하나둘셋"]
    pages = [page(n, "부록 신청 서식 제목 옆탭") for n in (1, 2, 3, 4)] + [page(5, "본문 문장이 충분히 길어서 키가 됩니다 하나둘셋")]
    result = printed(E.assign_pages(lines, pages, {}, heading_idx={0}), pages)
    assert result == [5, 5], result  # 제목은 자기 매칭 대신 뒤 본문 쪽을 물려받는다


def test_underline_markup_detected():
    """--underline 출력은 정확 일치 보강에서 줄이 빠지므로 경고 대상이다."""
    assert E.has_underline_markup(["앞", "(A) <u>밑줄</u> 뒤"])
    assert E.has_underline_markup(["I am \\_\\_\\_ to school."])
    assert not E.has_underline_markup(["~~취소~~ <mark>강조</mark>", "snake_case"])


def test_assign_pages_short_heading_keys_and_repeated_grams():
    """쪽 조각 색인은 전수 `key in 쪽키` 검색과 같은 쪽을 찾는다(짧은 제목 키, 한 쪽에 반복되는 조각 포함)."""
    pages = [
        page(1, "알파벳 문장이 길게 이어집니다 하나둘셋 알파벳 문장이 길게 이어집니다 하나둘셋"),  # 같은 조각이 한 쪽에 두 번
        page(2, "짧은제목 그리고 베타 문장이 충분히 길게 이어집니다 넷다섯여섯"),
        page(3, "감마 문장도 충분히 길게 이어집니다 일곱여덟아홉 짧은제목"),
    ]
    lines = [
        "알파벳 문장이 길게 이어집니다 하나둘셋",
        "짧은제목",  # 제목(5자 이상, key_len 미만): 2·3쪽에 나옴
        "베타 문장이 충분히 길게 이어집니다 넷다섯여섯",
        "감마 문장도 충분히 길게 이어집니다 일곱여덟아홉",
        "어느 쪽에도 없는 문장이 길게 이어집니다 영영영",
    ]
    result = printed(E.assign_pages(lines, pages, {}, heading_idx={1}), pages)
    assert result[:4] == [1, 2, 2, 3]


class _Run:
    def __init__(self, stdout):
        self.stdout = stdout


def _fake_subprocess(monkeypatch, n_pages, whole, per_page):
    calls = []

    def fake_run(cmd, **kw):
        calls.append(cmd)
        if cmd[0] == "pdfinfo":
            return _Run(f"Pages:          {n_pages}\n")
        if "-f" in cmd:
            return _Run(per_page[int(cmd[cmd.index("-f") + 1]) - 1])
        return _Run(whole)

    monkeypatch.setattr(E.subprocess, "run", fake_run)
    return calls


def test_pdf_pages_runs_pdftotext_once_and_matches_per_page_result(monkeypatch):
    per_page = ["첫 쪽 본문 내용\n   1\n\f", "둘째 쪽 본문 내용\n   2\n\f", "셋째 쪽 본문\n\f"]
    calls = _fake_subprocess(monkeypatch, 3, "".join(per_page), per_page)
    got = E.pdf_pages("x.pdf")
    assert [c[0] for c in calls] == ["pdfinfo", "pdftotext"]  # 쪽마다 기동하지 않는다
    assert calls[1] == ["pdftotext", "-layout", "x.pdf", "-"]
    assert [p["printed"] for p in got] == [1, 2, None]
    assert [p["key"] for p in got] == [re.sub(r"[\W_]+", "", t) for t in per_page]


def test_pdf_pages_falls_back_to_per_page_calls_when_split_count_differs(monkeypatch):
    per_page = ["첫 쪽\n   1\n\f", "둘째 쪽\n   2\n\f"]
    calls = _fake_subprocess(monkeypatch, 2, "첫 쪽\n   1\n\f", per_page)  # 한 쪽만 나온 것처럼 어긋남
    got = E.pdf_pages("x.pdf")
    assert [c[0] for c in calls] == ["pdfinfo", "pdftotext", "pdftotext", "pdftotext"]
    assert [p["printed"] for p in got] == [1, 2]


def test_annotation_does_not_spread_to_same_text_elsewhere():
    """같은 글이 한 자리에서만 취소선이면 다른 자리에는 긋지 않는다(최종보고서 델파이 표, 1.15.0)."""
    lines = ["| 1차 결과 | 월간 일정 운영 |", "| --- | --- |", "| 교무 | 월간 일정 운영 |", "", "2차 조사", "",
             "| 2차 결과 | 월간 일정 운영 |", "| --- | --- |", "| 교무 2 | 다른 일 |"]
    plain = lambda t: (t, t, False)
    annots = [plain("1차 결과"), plain("월간 일정 운영"), plain("교무"), plain("2차 조사"), plain("2차 결과"),
              ("월간 일정 운영", "~~월간 일정 운영~~", False), plain("교무 2"), plain("다른 일")]
    report = {}
    out = E.apply_annotations(lines, annots, report)
    assert out[0] == lines[0] and out[2] == lines[2]  # 둘째 행은 병합을 채운 복사본이라 첫 행을 따른다
    assert out[6] == "| 2차 결과 | ~~월간 일정 운영~~ |"
    assert report["annotation"]["unresolved"] == []


def test_annotation_left_out_when_position_is_ambiguous(capsys):
    lines = ["가", "나", "가"]
    annots = [("가", "가", False), ("가", "~~가~~", False), ("나", "나", False), ("가", "가", False)]
    report = {}
    assert E.apply_annotations(lines, annots, report) == lines
    assert report["annotation"]["unresolved"] == [(1, "가")]
    assert "확정하지 못해" in capsys.readouterr().err


def test_annotation_single_variant_applies_everywhere_and_quotes():
    lines = ["면담 인용문", "| a\\|b | x |"]
    annots = [("면담 인용문", "*면담 인용문*", True), ("a|b", "<mark>a|b</mark>", False)]
    assert E.apply_annotations(lines, annots, {}) == ["> *면담 인용문*", "| <mark>a\\|b</mark> | x |"]


# ---------------------------------------------------------------------------
# 자동 글머리표: hwpx-tomd 0.5.4부터 문단 앞에 기호가 붙는다. 옛 출력과 새 출력에 같은 서식을 입혀야 한다
# ---------------------------------------------------------------------------
def _bullet_hwpx(path):
    """paraPr 1은 사용자 정의 영역 글머리표, 2는 「o」. charPr 1은 파란색, 2는 취소선. style 1은 개요."""
    p = lambda text, pp=0, cp=0, st=0: (f'<hp:p paraPrIDRef="{pp}" styleIDRef="{st}"><hp:run charPrIDRef="{cp}">'
                                        f"<hp:t>{text}</hp:t></hp:run></hp:p>")
    cell = lambda inner: f"<hp:tc><hp:subList>{inner}</hp:subList></hp:tc>"
    ns = 'xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph" xmlns:hh="http://www.hancom.co.kr/hwpml/2011/head"'
    header = (f'<hh:head {ns}><hh:styles><hh:style id="0" name="바탕글"/><hh:style id="1" name="개요 1"/></hh:styles>'
              '<hh:charPr id="0"/><hh:charPr id="1" textColor="#0000FF"/><hh:charPr id="2"><hh:strikeout shape="SOLID"/></hh:charPr>'
              '<hh:bullet id="1" char="\uf09f"/><hh:bullet id="1" char="o"/>'
              '<hh:paraPr id="0"><hh:heading type="NONE" idRef="0"/></hh:paraPr>'
              '<hh:paraPr id="1"><hh:heading type="BULLET" idRef="1"/></hh:paraPr>'
              '<hh:paraPr id="2"><hh:heading type="BULLET" idRef="2"/></hh:paraPr></hh:head>')
    body = (p("장 제목", pp=1, st=1) + p("보통 글")
            + "<hp:p><hp:run><hp:tbl><hp:tr>" + cell(p("파란 항목", 1, 1) + p("지운 항목", 2, 2) + p("- 직접 친 항목", 0, 1))
            + cell(p("겹친 글", 1, 1) + p("가름") + p("겹친 글", 0, 0)) + "</hp:tr></hp:tbl></hp:run></hp:p>")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("Contents/header.xml", header)
        z.writestr("Contents/section0.xml", f"<sec {ns}>{body}</sec>")
    return path


BULLET_MD = ("{0}장 제목\n보통 글\n\n"
             "| {0}파란 항목<br>{1}지운 항목<br>- 직접 친 항목 | {0}겹친 글<br>가름<br>겹친 글 |\n| --- | --- |\n")


@pytest.mark.parametrize("marks", [("", ""), ("• ", "o ")], ids=["old-engine", "new-engine"])
def test_bullet_paragraphs_keep_styles_with_and_without_symbols(tmp_path, monkeypatch, marks):
    src, out, rep = tmp_path / "in.md", tmp_path / "out.md", tmp_path / "r.json"
    src.write_text(BULLET_MD.format(*marks), encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["hwpx_enrich.py", "--hwpx", str(_bullet_hwpx(tmp_path / "d.hwpx")), "--md", str(src),
                                     "--out", str(out), "--report", str(rep), "--heading", "개요 1:1"])
    E.main()
    a, b = marks
    lines = [ln for ln in out.read_text(encoding="utf-8").splitlines() if ln]
    assert lines == [
        f"# {a}장 제목", "보통 글",
        f"| {a}<mark>파란 항목</mark><br>{b}~~지운 항목~~<br><mark>- 직접 친 항목</mark>"
        f" | {a}<mark>겹친 글</mark><br>가름<br>겹친 글 |", "| --- | --- |"]
    report = json.loads(rep.read_text(encoding="utf-8"))
    assert report["annotation"]["replaced_segments"] == 4
    assert report["annotation"]["unresolved"] == report["annotation"]["unmatched"] == []
    assert report["alignment"]["aligned"] == 2


@pytest.mark.parametrize("marks", [("", ""), ("• ", "o ")], ids=["old-engine", "new-engine"])
def test_bullet_paragraphs_dropped_by_style(tmp_path, monkeypatch, marks):
    """삭제 스타일의 글머리표 문단은 기호가 붙어 있어도 지운다."""
    src, out = tmp_path / "in.md", tmp_path / "out.md"
    src.write_text(BULLET_MD.format(*marks), encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["hwpx_enrich.py", "--hwpx", str(_bullet_hwpx(tmp_path / "d.hwpx")), "--md", str(src),
                                     "--out", str(out), "--drop-style", "개요 1"])
    E.main()
    assert out.read_text(encoding="utf-8").splitlines()[0] == "보통 글"


def _enrich_bullets(tmp_path, monkeypatch, md, body, bullets, *args):
    """body: (글, paraPr, charPr, style) 목록. paraPr은 test_bullet_symbols_match_engine과 같은 정의를 쓴다."""
    ns = 'xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph" xmlns:hh="http://www.hancom.co.kr/hwpml/2011/head"'
    paras = "".join(f'<hp:p paraPrIDRef="{pp}" styleIDRef="{st}"><hp:run charPrIDRef="{cp}"><hp:t>{text}</hp:t></hp:run></hp:p>'
                    for text, pp, cp, st in body)
    header = (f'<hh:head {ns}><hh:style id="0" name="바탕글"/><hh:style id="1" name="개요 1"/><hh:charPr id="0"/>'
              '<hh:charPr id="1" textColor="#0000FF"/><hh:charPr id="2"><hh:strikeout shape="SOLID"/></hh:charPr>' + bullets + "</hh:head>")
    with zipfile.ZipFile(tmp_path / "d.hwpx", "w") as z:
        z.writestr("Contents/header.xml", header)
        z.writestr("Contents/section0.xml", f"<sec {ns}>{paras}</sec>")
    (tmp_path / "in.md").write_text(md, encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["hwpx_enrich.py", "--hwpx", str(tmp_path / "d.hwpx"), "--md", str(tmp_path / "in.md"),
                                     "--out", str(tmp_path / "out.md"), *args])
    E.main()
    return [ln for ln in (tmp_path / "out.md").read_text(encoding="utf-8").splitlines() if ln]


def _enrich_body(tmp_path, monkeypatch, md, body):
    """본문 XML을 그대로 받는다. charPr 1은 파란색, 2는 취소선."""
    _enrich_bullets(tmp_path, monkeypatch, md, [], "")
    ns = 'xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph"'
    header = zipfile.ZipFile(tmp_path / "d.hwpx").read("Contents/header.xml")
    with zipfile.ZipFile(tmp_path / "d.hwpx", "w") as z:
        z.writestr("Contents/header.xml", header)
        z.writestr("Contents/section0.xml", f"<sec {ns}>{body}</sec>")
    E.main()
    return (tmp_path / "out.md").read_text(encoding="utf-8")


def _checkbox(checked_char):
    return (f'<hh:bullet id="1" char="□" checkedChar="{checked_char}" useImage="0"><hh:paraHead checkable="1"/></hh:bullet>'
            '<hh:paraPr id="1" checked="0"><hh:heading type="BULLET" idRef="1"/></hh:paraPr>'
            '<hh:paraPr id="2" checked="1"><hh:heading type="BULLET" idRef="1"/></hh:paraPr>')


@pytest.mark.parametrize("off, on, char", [("", "", "☑"), ("□ ", "☑ ", "☑"), ("□ ", "☑ ", "\uf0fe"), ("□ ", "V ", "V")],
                         ids=["old-engine", "new-engine", "private-use", "letter"])
def test_same_choices_checked_and_unchecked(tmp_path, monkeypatch, off, on, char):
    """같은 선택지가 체크된 자리와 안 된 자리에 되풀이돼도 자리마다 맞는 서식을 입힌다."""
    body = [("1번 문항", 0, 0, 1), ("예", 1, 0, 0), ("아니오", 2, 1, 0),
            ("2번 문항", 0, 0, 1), ("예", 2, 1, 0), ("아니오", 1, 0, 0)]
    md = f"1번 문항\n{off}예\n{on}아니오\n2번 문항\n{on}예\n{off}아니오\n"
    assert _enrich_bullets(tmp_path, monkeypatch, md, body, _checkbox(char), "--heading", "개요 1:2") == [
        "## 1번 문항", f"{off}예", f"{on}<mark>아니오</mark>", "## 2번 문항", f"{on}<mark>예</mark>", f"{off}아니오"]


DASH = '<hh:bullet id="1" char="-"/><hh:paraPr id="1"><hh:heading type="BULLET" idRef="1"/></hh:paraPr>'


def test_typed_symbol_does_not_lend_its_style_to_bullet_paragraph(tmp_path, monkeypatch):
    body = [("- 삭제 항목", 0, 2, 0), ("사이 글", 0, 0, 0), ("삭제 항목", 1, 0, 0)]
    assert _enrich_bullets(tmp_path, monkeypatch, "- 삭제 항목\n사이 글\n- 삭제 항목\n", body, DASH) == [
        "~~- 삭제 항목~~", "사이 글", "- 삭제 항목"]
    assert _enrich_bullets(tmp_path, monkeypatch, "- 삭제 항목\n사이 글\n삭제 항목\n", body, DASH) == [
        "~~- 삭제 항목~~", "사이 글", "삭제 항목"]


def test_old_output_with_joined_cell_paragraphs_keeps_styles(tmp_path, monkeypatch):
    """`--cell-br` 없는 옛 출력에서 칸이 「※」 문단과 글머리표 문단을 이어 붙여도 기호로 오해하지 않는다."""
    body = [("※", 0, 0, 0), ("유의 사항", 1, 0, 0), ("파란 항목", 1, 1, 1)]
    out = _enrich_bullets(tmp_path, monkeypatch, "| ※ 유의 사항 |\n| --- |\n\n파란 항목\n", body, DASH, "--heading", "개요 1:1")
    assert out[-1] == "# <mark>파란 항목</mark>"


def test_bullet_symbols_match_engine(tmp_path):
    """기호를 정하는 규칙은 엔진의 것을 옮겨 적었으므로 실제 엔진과 묶어 둔다."""
    core = pytest.importorskip("hwpx_tomd.core")
    if not hasattr(core, "_bullet_symbols"):
        pytest.skip("hwpx-tomd 0.5.4 미만")
    assert E.PRIVATE_BULLETS == core._PRIVATE_BULLETS
    ns = 'xmlns:hh="http://www.hancom.co.kr/hwpml/2011/head"'
    for ids in ("1", "2", "3", "4", "5"), ("1",) * 5:
        chars = ["-", "\uf09f", "\ue123", "", "□"]
        bullets = "".join(f'<hh:bullet id="{i}" char="{c}" checkedChar="V" useImage="{int(n == 0)}"><hh:paraHead checkable="{int(n == 4)}"/></hh:bullet>'
                          for n, (i, c) in enumerate(zip(ids, chars)))
        paras = "".join(f'<hh:paraPr id="{n}{k}" checked="{k}"><hh:heading type="BULLET" idRef="{n}"/></hh:paraPr>'
                        for n in range(1, 7) for k in (0, 1))
        root = E.ET.fromstring(f"<hh:head {ns}>{bullets}{paras}</hh:head>")
        assert E.bullet_symbols(root) == {k: v for k, v in core._bullet_symbols(root).items() if v}


@pytest.mark.parametrize("shape, expected", [("3D", "문장"), ("THICK3D", "문장"), ("SOLID", "~~문장~~"), ("DOUBLE_SLIM", "~~문장~~")])
def test_3d_strikeout_shapes_mean_no_strikeout(tmp_path, monkeypatch, shape, expected):
    """한컴은 취소선이 없는 글자에도 3D 계열 모양을 적는다. 인쇄하면 선이 없다."""
    charpr = f'<hh:charPr id="3"><hh:strikeout shape="{shape}" color="#000000"/></hh:charPr>'
    assert _enrich_bullets(tmp_path, monkeypatch, "문장\n", [("문장", 0, 3, 0)], charpr) == [expected]


# ---------------------------------------------------------------------------
# 번호: hwpx-tomd는 각주·미주 표시와 표·그림 번호를 문단의 글에 끼워 넣는다. 같은 글을 만들어야 짝을 찾는다
# ---------------------------------------------------------------------------
NUMBER_MD = "서론1)\n1) 출처는 누리집\n지운 말문2）이다.\n문2） 풀이\n<표 3> 제목\n"


def _number_hwpx(path):
    """제목 뒤의 각주(한컴 저장 방식), 지운 말 뒤의 미주, 파란 표 제목. charPr 1은 파란색, 2는 취소선. style 1은 개요."""
    run = lambda inner, cp=0: f'<hp:run charPrIDRef="{cp}">{inner}</hp:run>'
    num = lambda n, kind: f'<hp:ctrl><hp:autoNum num="{n}" numType="{kind}"/></hp:ctrl>'
    note = lambda tag, n, ends, inner: (f'<hp:ctrl><hp:{tag} number="{n}" {ends}><hp:subList><hp:p styleIDRef="0">{inner}</hp:p>'
                                        f"</hp:subList></hp:{tag}></hp:ctrl>")
    ns = 'xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph" xmlns:hh="http://www.hancom.co.kr/hwpml/2011/head"'
    foot = note("footNote", 1, 'suffixChar="41"', run(num(1, "FOOTNOTE") + "<hp:t> 출처는 </hp:t>") + run("<hp:t>누리집</hp:t>", 1))
    end = note("endNote", 2, 'prefixChar="47928" suffixChar="65289"', run(num(2, "ENDNOTE") + "<hp:t> 풀이</hp:t>"))
    body = (f'<hp:p styleIDRef="1">{run("<hp:t>서론</hp:t>" + foot)}</hp:p>'
            f'<hp:p styleIDRef="0">{run("<hp:t>지운 말</hp:t>" + end, 2)}{run("<hp:t>이다.</hp:t>")}</hp:p>'
            f'<hp:p styleIDRef="0">{run("<hp:t>&lt;표 </hp:t>" + num(3, "TABLE") + "<hp:t>&gt; 제목</hp:t>", 1)}</hp:p>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("Contents/header.xml", f'<hh:head {ns}><hh:style id="0" name="바탕글"/><hh:style id="1" name="개요 1"/><hh:charPr id="0"/>'
                   '<hh:charPr id="1" textColor="#0000FF"/><hh:charPr id="2"><hh:strikeout shape="SOLID"/></hh:charPr></hh:head>')
        z.writestr("Contents/section0.xml", f"<sec {ns}>{body}</sec>")
    return path


@pytest.mark.parametrize("md, expected", [
    (NUMBER_MD, ["# 서론1)", "1) 출처는 <mark>누리집</mark>", "~~지운 말문2）~~이다.", "문2） 풀이", "<mark><표 3> 제목</mark>"]),
    # hwpx-tomd 0.5.2까지는 각주 표시가 없고 문장이 각주 자리에서 끊긴다
    ("서론\n출처는 누리집\n지운 말\n2 풀이\n이다.\n<표 3> 제목\n",
     ["# 서론", "출처는 <mark>누리집</mark>", "지운 말", "2 풀이", "이다.", "<mark><표 3> 제목</mark>"]),
], ids=["new-engine", "old-engine"])
def test_paragraphs_with_numbers_keep_styles(tmp_path, monkeypatch, md, expected):
    """각주·미주 표시나 표·그림 번호가 든 문단에도 제목·취소선·글자색을 입힌다."""
    (tmp_path / "in.md").write_text(md, encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["hwpx_enrich.py", "--hwpx", str(_number_hwpx(tmp_path / "d.hwpx")), "--md", str(tmp_path / "in.md"),
                                     "--out", str(tmp_path / "out.md"), "--heading", "개요 1:1"])
    E.main()
    assert [ln for ln in (tmp_path / "out.md").read_text(encoding="utf-8").splitlines() if ln] == expected


def test_number_text_matches_engine(tmp_path):
    """번호를 끼우는 규칙은 엔진의 것을 옮겨 적었으므로 실제 엔진의 출력과 묶어 둔다."""
    core = pytest.importorskip("hwpx_tomd.core")
    if not hasattr(core, "_note_char"):
        pytest.skip("hwpx-tomd 0.5.5 미만")
    assert [ln for ln in core.to_markdown(_number_hwpx(tmp_path / "d.hwpx")).splitlines() if ln] == NUMBER_MD.splitlines()
    ns = 'xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph"'
    ends = ["", 'suffixChar=")"'] + [f'prefixChar="{v}" suffixChar="{v}"' for v in ("41", "0", "1", "55296", "65289", "99999999", "(")]
    for num in ("", 'num="3" number="3"'):
        for end in ends:
            for kind in ("TABLE", "PAGE", "FOOTNOTE", "ENDNOTE"):
                auto = E.ET.fromstring(f'<hp:ctrl {ns}><hp:autoNum {num} numType="{kind}"><hp:autoNumFormat {end}/></hp:autoNum></hp:ctrl>')
                assert E.number_text(auto) == core.autonum_text(auto[0])
            for tag in ("footNote", "endNote"):
                note = E.ET.fromstring(f"<hp:ctrl {ns}><hp:{tag} {num} {end}/></hp:ctrl>")
                assert E.number_text(note) == core.note_mark(note[0])


def _p(inner, cp=0):
    return f'<hp:p><hp:run charPrIDRef="{cp}">{inner}</hp:run></hp:p>'


def _tbl(*cells, side="", title=""):
    """title을 주면 「<표 1> 제목」 꼴의 표 제목을 단다. 파일에는 제목이 늘 칸보다 먼저 적혀 있다."""
    caption = (f'<hp:caption side="{side}"><hp:subList>{_p(title)}</hp:subList></hp:caption>') if title else ""
    return f"<hp:tbl>{caption}<hp:tr>" + "".join(f"<hp:tc><hp:subList>{c}</hp:subList></hp:tc>" for c in cells) + "</hp:tr></hp:tbl>"


def _title(n, text):
    return f'<hp:t>&lt;표 </hp:t><hp:ctrl><hp:autoNum num="{n}" numType="TABLE"/></hp:ctrl><hp:t>&gt; {text}</hp:t>'


YES, NOTE = "<hp:t>예</hp:t>", f'<hp:ctrl><hp:footNote number="1" suffixChar="41"><hp:subList>{_p("<hp:t>풀이</hp:t>")}</hp:subList></hp:footNote></hp:ctrl>'
ENGINE_ORDER = {
    "caption-below": (_p(_tbl(_p(YES), side="BOTTOM", title=_title(1, "갑"))) + _p(_tbl(_p(YES, 2), side="BOTTOM", title=_title(2, "을"))),
                      "| 예 |\n| --- |\n\n<표 1> 갑\n\n| ~~예~~ |\n| --- |\n\n<표 2> 을\n"),
    "caption-above": (_p(_tbl(_p(YES), side="TOP", title=_title(1, "갑"))) + _p(_tbl(_p(YES, 2), side="TOP", title=_title(2, "을"))),
                      "<표 1> 갑\n\n| 예 |\n| --- |\n\n<표 2> 을\n\n| ~~예~~ |\n| --- |\n"),
    "note-in-cell": (_p(_tbl(_p("<hp:t>가</hp:t>" + NOTE) + _p(YES), _p(YES, 2))),
                     "| 가1)<br>예<br>1) 풀이 | ~~예~~ |\n| --- | --- |\n"),
    "table-in-cell": (_p(_tbl(_p("<hp:t>가</hp:t>" + _tbl(_p(YES), side="BOTTOM", title=_title(2, "을"))), _p(YES, 2), side="BOTTOM", title=_title(1, "갑"))),
                      "| 가 | ~~예~~ |\n| --- | --- |\n\n| 예 |\n| --- |\n<표 2> 을\n\n<표 1> 갑\n"),
    "text-after-table": (_p(_tbl(_p(YES)) + "<hp:t>갑</hp:t>") + _p(_tbl(_p(YES, 2)) + "<hp:t>을</hp:t>"),
                         "| 예 |\n| --- |\n\n갑\n\n| ~~예~~ |\n| --- |\n\n을\n"),
}


@pytest.mark.parametrize("body, md", ENGINE_ORDER.values(), ids=ENGINE_ORDER)
def test_styles_stay_in_place_where_engine_moves_text(tmp_path, monkeypatch, body, md):
    """엔진은 표 아래 제목, 칸 안의 각주 글, 칸 속의 표, 표 뒤에 이어 친 글을 파일과 다른 차례로 낸다. 서식이 옆으로 넘어가면 안 된다."""
    plain = md.replace("~~", "")
    assert _enrich_body(tmp_path, monkeypatch, plain, body) == md
    core = pytest.importorskip("hwpx_tomd.core")
    if hasattr(core, "_note_char"):  # 0.5.5 이상
        assert core.to_markdown(tmp_path / "d.hwpx", cell_br=True).strip() == plain.strip()
