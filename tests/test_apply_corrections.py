"""apply_corrections 쪽 한정 치환.

hwpx_enrich는 인쇄 쪽 번호가 없으면 `p.pdfN`, `--page-label-rule`이면 `p.Ⅰ-5`처럼 숫자가 아닌
라벨을 쓴다. 숫자로 시작하는 주석만 경계이고, 라벨 쪽 본문은 앞 숫자 쪽 구간에 속한다(주석 없는 쪽과 같음).
라벨을 경계로 삼으면 간지(번호 없는 쪽) 뒤 본문을 숫자 원본 쪽으로 지정할 수 없게 된다.
"""
import csv
import sys

import pytest

from _load import load

A = load("scripts/apply_corrections.py", "apply_corrections")


def run(text, wanted, src="X", dst="Y"):
    segs = A.split_by_page(text)
    segs, n = A.replace_in_pages(segs, wanted, src, dst)
    return "".join(s for _, s in segs), n


def test_label_page_body_belongs_to_preceding_numeric_page():
    # 간지(p.pdf15) 뒤 인쇄 14쪽 본문을 원본 쪽 14로 지정할 수 있다.
    text = ("<!-- p.3 (pdf 5) -->\n## 1. 절\n본문\n<!-- p.pdf15 (pdf 15) -->\n# Ⅱ. 장\n"
            "장 도입 2025년 오인식\n<!-- p.25 (pdf 25) -->\n2025년 정상\n")
    out, n = run(text, {14}, "2025년 오인식", "2024년 오인식")
    assert n == 1
    assert "2025년 정상" in out


def test_numeric_pages_keep_spanning_behavior():
    # 표 한 덩어리가 3~4쪽에 걸치면 4쪽 주석이 없다. 원본 쪽 4는 3쪽 구간에서 찾는다.
    text = "<!-- p.3 (pdf 3) -->\nX\n<!-- p.5 (pdf 5) -->\nX\n"
    out, n = run(text, {4})
    assert n == 1
    assert out == "<!-- p.3 (pdf 3) -->\nY\n<!-- p.5 (pdf 5) -->\nX\n"


def test_pdf_prefixed_original_page_is_not_a_printed_page():
    # pdf15의 뒷자리 5가 인쇄 쪽 5로 새면 엉뚱한 쪽을 조용히 치환한다.
    assert A.printed_pages("pdf15") == set()
    assert A.printed_pages("pdf123") == set()
    assert A.printed_pages("12, pdf15") == {12}
    assert A.printed_pages("pdf7") == set()
    assert A.printed_pages("pdf5, 5") == {5}
    assert A.printed_pages("5, 6 외") == {5, 6}


def test_main_sends_pdf_prefixed_page_to_global_path(tmp_path, monkeypatch):
    # 원본 쪽 `pdf16`은 인쇄 쪽 6이 아니다: 6쪽만 바꾸지 않고 전역 치환(경고)으로 간다.
    md = tmp_path / "in.md"
    md.write_text("<!-- p.5 (pdf 7) -->\n2025년\n<!-- p.6 (pdf 8) -->\n2025년\n", encoding="utf-8")
    rows = [{"문서": "D", "원본 쪽": "pdf16", "원문": "2025년", "수정문": "2024년",
             "유형": "오탈자", "처리": "적용", "근거": "", "비고": ""}]
    with open(tmp_path / "c.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=A.COLS)
        w.writeheader()
        w.writerows(rows)
    out = tmp_path / "out.md"
    monkeypatch.setattr(sys, "argv", ["apply_corrections.py", "--csv", str(tmp_path / "c.csv"), "--doc", "D",
                                      "--in", str(md), "--out", str(out)])
    A.main()
    assert out.read_text(encoding="utf-8").count("2024년") == 2


def run_main(tmp_path, monkeypatch, text, rows):
    """rows: (원본 쪽, 원문, 수정문) 또는 (원본 쪽, 원문, 수정문, 유형)."""
    (tmp_path / "in.md").write_text(text, encoding="utf-8")
    with open(tmp_path / "c.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=A.COLS)
        w.writeheader()
        for r in rows:
            page, src, dst = r[:3]
            w.writerow({"문서": "D", "원본 쪽": page, "원문": src, "수정문": dst,
                        "유형": r[3] if len(r) > 3 else "오탈자", "처리": "적용", "근거": "", "비고": ""})
    out = tmp_path / "out.md"
    monkeypatch.setattr(sys, "argv", ["apply_corrections.py", "--csv", str(tmp_path / "c.csv"), "--doc", "D",
                                      "--in", str(tmp_path / "in.md"), "--out", str(out)])
    A.main()
    return out.read_text(encoding="utf-8")


PAGED = "<!-- p.1 (pdf 1) -->\n가나 다라\n<!-- p.2 (pdf 2) -->\n마바 사아\n"


def test_page_scoped_row_keeps_earlier_global_rows(tmp_path, monkeypatch):
    # 쪽 지정 행이 처음에 나눠 둔 구간으로 글을 되살려 앞선 전역 치환을 지우던 결함.
    out = run_main(tmp_path, monkeypatch, PAGED,
                   [("2", "마바", "MB"), ("", "가나", "GN"), ("2", "사아", "SA"), ("", "다라", "DR")])
    assert "GN DR" in out and "MB SA" in out


def test_truncated_page_list_is_not_a_scope(tmp_path, monkeypatch):
    # 자동으로 채운 「1 외」는 줄인 목록이다. 적힌 쪽만 고치면 나머지 쪽이 조용히 남는다.
    out = run_main(tmp_path, monkeypatch, "<!-- p.1 -->\n오타\n<!-- p.2 -->\n오타\n", [("1 외", "오타", "정타")])
    assert "오타" not in out


def test_source_left_outside_named_pages_is_warned(tmp_path, monkeypatch, capsys):
    run_main(tmp_path, monkeypatch, "<!-- p.1 -->\n오타\n<!-- p.2 -->\n오타\n", [("1", "오타", "정타")])
    assert "지정 쪽 밖에 원문 1회" in capsys.readouterr().err


def test_chained_rows_pass_final_check(tmp_path, monkeypatch):
    # 뒤 행이 앞 행의 수정문을 다시 고치거나 통째로 바꾸는 것은 되돌림이 아니다.
    out = run_main(tmp_path, monkeypatch, PAGED,
                   [("", "가나", "가나나"), ("1", "가나나", "GN"), ("", "GN 다라", "Z")])
    assert "Z" in out


def test_final_check_reports_lost_rows():
    log = [{"src": "가", "dst": "나", "n": 1, "src_left": 0, "dst_seen": 1}]
    assert A.lost_corrections("나", log) == []
    assert len(A.lost_corrections("가", log)) == 2  # 수정문 사라짐 + 원문 되살아남
    # 개인정보 삭제처럼 수정문이 빈 행은 원문이 돌아왔는지로 본다.
    gone = [{"src": "전화", "dst": "", "n": 1, "src_left": 0, "dst_seen": 0}]
    assert A.lost_corrections("", gone) == []
    assert len(A.lost_corrections("전화", gone)) == 1


def test_main_fails_closed_when_a_correction_is_lost(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "lost_corrections", lambda text, log: ["사라짐"])
    try:
        run_main(tmp_path, monkeypatch, PAGED, [("", "가나", "GN")])
    except SystemExit as e:
        assert e.code == 1
    else:
        raise AssertionError("오류 종료해야 한다")
    assert not (tmp_path / "out.md").exists()


def _main_with(tmp_path, monkeypatch, doc, treat):
    md = tmp_path / "in.md"
    md.write_text("가\n", encoding="utf-8")
    with open(tmp_path / "c.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=A.COLS)
        w.writeheader()
        w.writerow({"문서": doc, "원본 쪽": "", "원문": "가", "수정문": "나", "유형": "오탈자", "처리": treat, "근거": "", "비고": ""})
    out = tmp_path / "out.md"
    monkeypatch.setattr(sys, "argv", ["apply_corrections.py", "--csv", str(tmp_path / "c.csv"), "--doc", "D",
                                      "--in", str(md), "--out", str(out)])
    with pytest.raises(SystemExit) as e:
        A.main()
    assert not out.exists()
    return str(e.value)


def test_unknown_treatment_and_missing_doc_are_errors(tmp_path, monkeypatch):
    # 「적욤」이나 문서 이름 오자는 0건 적용으로 조용히 성공하지 않는다.
    assert "적욤" in _main_with(tmp_path, monkeypatch, "D", "적욤")
    assert "행이 없음" in _main_with(tmp_path, monkeypatch, "다른 문서", "적용")
