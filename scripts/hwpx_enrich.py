#!/usr/bin/env python3
"""hwpx-tomd 출력(Markdown)에 HWPX 원본의 서식·구조 메타를 결정론적으로 입힌다.

hwpx_local(hwpx-tomd)은 본문·표를 정확히 옮기지만 다음 정보를 버린다.
  ① 제목 수준(개요 스타일)  ② 취소선·글자색 런  ③ 원본 쪽 번호(PDF 인쇄본 기준)
이 스크립트는 같은 HWPX의 header.xml(charPr·style)과 section*.xml을 다시 읽어
  ① 스타일 → `#` 제목 승격  ② `~~취소선~~`·`<mark>강조색</mark>`  ③ `<!-- p.N -->`
을 hwpx-tomd 출력 위에 **문단 단위 정확 일치**로만 덧입힌다(추론 없음). 일치하지
않은 항목은 보고서에 남기고 조용히 넘어가지 않는다.

쪽 번호는 kordoc 등의 추정 페이지네이션이 아니라 **인쇄 PDF의 실제 쪽**을 쓴다
(`--pdf` 지정 시 pdftotext로 쪽별 텍스트를 뽑아 문단을 정렬). PDF 바닥글의 인쇄
번호가 있으면 그 번호를, 없으면 PDF 순번을 적는다.

사용 예:
  python hwpx_enrich.py --hwpx 보고서.hwpx --md 보고서_hwpxlocal.md \
      --pdf 보고서.pdf --heading "바탕글 사본6:1,개요 2:2,개요 3:3,개요 4:4,개요 5:5,개요 6:6" \
      --drop-style 간지번호,장숫자 --drop-regex '^:: 장애유형별|^P∙A∙R∙T$' \
      --mark-color 0000FF,0611F2 --out 보고서_enriched.md --report report.json

원칙: 입력 md의 본문 글자는 바꾸지 않는다(제목 기호·마커·주석·삭제 규칙에 걸린 줄만 다룬다).
"""
from __future__ import annotations

import argparse
import bisect
import json
import os
import re
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict
from xml.etree import ElementTree as ET

NS = {
    "hp": "http://www.hancom.co.kr/hwpml/2011/paragraph",
    "hh": "http://www.hancom.co.kr/hwpml/2011/head",
}


def local(tag: str) -> str:
    return tag.split("}")[-1]


def norm_ws(s: str) -> str:
    return " ".join(s.split())


# ----------------------------------------------------------------------------
# HWPX 읽기
# ----------------------------------------------------------------------------
# hwpx-tomd가 사용자 정의 영역의 글머리 기호(Wingdings)를 바꿔 내는 글자. 엔진의 표와 같아야 한다
PRIVATE_BULLETS = {0xF000 + code: char for code, char in {
    0x45: "☜", 0x46: "☞", 0x6C: "●", 0x6D: "❍", 0x6E: "■", 0x6F: "□", 0x70: "□", 0x71: "❑", 0x72: "❒",
    0x73: "◆", 0x74: "◆", 0x75: "◆", 0x76: "❖", 0x77: "◆", 0x78: "☒", 0x9E: "·", 0x9F: "•", 0xA0: "▪",
    0xA1: "○", 0xA2: "○", 0xA3: "○", 0xA4: "⊙", 0xA5: "◎", 0xA6: "❍", 0xA7: "▪", 0xA8: "□", 0xAA: "✦",
    0xAB: "★", 0xAC: "✶", 0xAE: "✹", 0xAF: "✵", 0xD8: "➢", 0xDC: "➲", 0xE0: "→", 0xE8: "➔", 0xF0: "⇨",
    0xFB: "✗", 0xFC: "✓", 0xFD: "☒", 0xFE: "☑",
}.items()}


def bullet_symbols(root) -> dict:
    """글머리표가 걸린 paraPr id -> hwpx-tomd(0.5.4 이상)가 문단 앞에 붙이는 기호. 엔진의 규칙과 같다."""
    defs = list(root.iter(f"{{{NS['hh']}}}bullet"))
    by_ref = {b.get("id"): b for b in defs}
    if len(by_ref) < len(defs):  # hwp2hwpx 변환본은 id가 모두 1이고 idRef가 정의된 차례를 가리킨다
        by_ref = {str(n): b for n, b in enumerate(defs, 1)}
    out = {}
    for pp in root.iter(f"{{{NS['hh']}}}paraPr"):
        hd = pp.find("hh:heading", NS)
        if hd is None or (hd.get("type") or "").upper() != "BULLET" or hd.get("idRef") not in by_ref:
            continue
        b = by_ref[hd.get("idRef")]
        char = (b.get("char") or "").strip()
        if pp.get("checked") == "1" and any(sub.get("checkable") == "1" for sub in b):
            char = (b.get("checkedChar") or "").strip() or char
        if b.get("useImage") == "1":
            char = "•"
        char = "".join(PRIVATE_BULLETS.get(ord(c), "•") if "\ue000" <= c <= "\uf8ff" or c >= "\U000f0000" else c for c in char)
        if char:
            out[pp.get("id")] = char
    return out


def read_header(z: zipfile.ZipFile):
    root = ET.fromstring(z.read("Contents/header.xml"))
    styles = {}
    for st in root.iter(f"{{{NS['hh']}}}style"):
        styles[st.get("id")] = st.get("name", "")
    charpr = {}
    for cp in root.iter(f"{{{NS['hh']}}}charPr"):
        strike = False
        so = cp.find("hh:strikeout", NS)
        # 한컴은 취소선이 없는 글자에도 3D 계열 모양을 적는다(인쇄하면 선이 없다)
        if so is not None and (so.get("shape") or "NONE").upper() not in ("NONE", "3D", "REV3D", "THICK3D", "THICKREV3D"):
            strike = True
        color = (cp.get("textColor") or "").lstrip("#").upper()
        italic = cp.find("hh:italic", NS) is not None
        charpr[cp.get("id")] = {"strike": strike, "color": color, "italic": italic}
    return styles, charpr, bullet_symbols(root)


def t_text(t_elem) -> str:
    """hwpx-tomd의 t_full_text와 같은 규칙: tab/lineBreak는 공백, tail 보존."""
    parts = [t_elem.text or ""]
    for child in t_elem:
        if local(child.tag) in ("tab", "lineBreak", "br"):
            parts.append(" ")
        else:
            parts.append("".join(child.itertext()))
        parts.append(child.tail or "")
    return "".join(parts)


def note_mark(note) -> str:
    """hwpx-tomd가 본문 자리와 각주·미주 글 앞에 두는 표시(「1)」). 엔진의 note_mark와 같은 규칙이다."""
    def char(value):  # 한컴은 앞뒤 글자를 글자 번호("41")로, hwp2hwpx는 글자 그대로 저장한다
        if not value or not value.isdecimal():
            return value or ""
        return chr(int(value)) if int(value) <= 0xFFFF and chr(int(value)).isprintable() else ""
    num = note.get("number") or ""
    return f"{char(note.get('prefixChar'))}{num}{char(note.get('suffixChar'))}" if num else ""


def number_text(ctrl) -> str:
    """<hp:ctrl>에서 hwpx-tomd가 문단의 글에 끼우는 번호: 각주·미주 표시와 표·그림 등의 자동 번호."""
    out = []
    for c in ctrl:
        if local(c.tag) in ("footNote", "endNote"):
            out.append(note_mark(c))
        elif local(c.tag) == "autoNum" and (c.get("numType") or "").upper() not in ("FOOTNOTE", "ENDNOTE"):
            fmt = c.find("hp:autoNumFormat", NS)
            ends = {} if fmt is None else fmt
            out.append(f"{ends.get('prefixChar') or ''}{c.get('num') or ''}{ends.get('suffixChar') or ''}")
    return "".join(out)


def para_runs(p_elem, charpr, mark_colors, italic=False, numbers=False):
    """문단 직속 run들의 (텍스트, strike, mark, italic) 목록. 중첩 표·글상자는 제외.

    italic=True(--italic)면 기울임 run을 표시해 annotate가 *…*로, 문단 전체 기울임은 인용(> *…*)으로 낸다.
    numbers=True면 각주·미주 표시와 자동 번호를 제자리에 끼운다.
    """
    runs = []
    for run in p_elem.findall("hp:run", NS):
        cp = charpr.get(run.get("charPrIDRef"), {"strike": False, "color": "", "italic": False})
        txt = "".join(t_text(c) if local(c.tag) == "t" else number_text(c)
                      for c in run if local(c.tag) == "t" or numbers and local(c.tag) == "ctrl")
        if not txt:
            continue
        runs.append((txt, cp["strike"], cp["color"] in mark_colors, italic and cp.get("italic", False)))
    return runs


def annotate(runs) -> tuple[str, str, bool]:
    """(원문 정규화, 주석 적용 정규화, 문단 전체 기울임 여부).

    인접 동일 서식 런은 합치고 마커 안쪽 공백은 밖으로 뺀다. 면담 인용문처럼 문단 전체가
    기울임이면 세 번째 값이 True이고, 호출자가 표 밖 줄에 한해 인용(`> `)으로 만든다.
    """
    plain = norm_ws("".join(r[0] for r in runs))
    merged = []
    for txt, strike, mark, italic in runs:
        if merged and merged[-1][1:] == [strike, mark, italic]:
            merged[-1][0] += txt
        else:
            merged.append([txt, strike, mark, italic])
    out = []
    for txt, strike, mark, italic in merged:
        if not (strike or mark or italic):
            out.append(txt)
            continue
        lead = txt[: len(txt) - len(txt.lstrip())]
        trail = txt[len(txt.rstrip()):]
        core = txt.strip()
        if not core:
            out.append(txt)
            continue
        if mark:
            core = f"<mark>{core}</mark>"
        if strike:
            core = f"~~{core}~~"
        if italic:
            core = f"*{core}*"
        out.append(lead + core + trail)
    whole_italic = bool(merged) and all(m[3] for m in merged if m[0].strip())
    return plain, norm_ws("".join(out)), whole_italic


def engine_order(root):
    """(글이 있는 문단 목록, {각주·미주의 첫 문단: 표시}). 목록은 hwpx-tomd가 글을 내는 차례다.

    파일에 적힌 차례와 네 곳이 다르다. 표 뒤에 이어 친 글은 그 표 뒤에, 칸 속의 표는 바깥 표 뒤에, 위 제목이 아닌 표
    제목은 그 표 뒤에, 각주·미주의 글은 문단(표에서는 칸) 뒤에 나온다. 차례가 다르면 같은 글이 든 옆자리로 서식이 넘어간다.
    """
    order, seen, heads = [], set(), {}

    def rec(node, p, notes, inner):
        for c in node:
            tag = local(c.tag)
            if p is not None and p not in seen and (tag == "t" and t_text(c).strip() or tag == "ctrl" and number_text(c)):
                seen.add(p)
                order.append(p)
            if tag in ("footNote", "endNote"):
                notes.append(c)
            elif tag != "tbl":
                rec(c, c if tag == "p" else p, notes, inner)
            elif inner is None:
                table(c)
            else:
                inner.append(c)

    def block(box, inner=None):
        """최상위 문단, 칸, 표 제목, 각주 하나. 칸이면 그 속의 표를 inner에 모은다."""
        notes = []
        rec(box, box if local(box.tag) == "p" else None, notes, inner)
        for note in notes:
            first = len(order)
            block(note)
            if len(order) > first:
                heads[order[first]] = note_mark(note)

    def table(tbl):
        cap = tbl.find("hp:caption", NS)
        above = cap is not None and (cap.get("side") or "").upper() == "TOP"
        if above:
            block(cap)
        inner = []
        for cell in tbl.iterfind("hp:tr/hp:tc", NS):
            block(cell, inner)
        for t in inner:
            table(t)
        if cap is not None and not above:
            block(cap)

    for p in root.findall("hp:p", NS):
        block(p)
    return order, heads


def walk_sections(z: zipfile.ZipFile, charpr, mark_colors, italic=False, bullets=None, shown=frozenset()):
    """section*.xml을 순서대로 걸어 (최상위 문단 목록, 서식 주석 목록, 스타일별 글)을 만든다.

    세 목록의 글마다 글머리 기호(없으면 None)를 함께 담는다. add_bullets가 md에 맞춰 붙이거나 뗀다.
    shown은 md의 조각들이다. 번호를 끼운 글이 거기 있으면 그 글을, 없으면 번호 없는 글을 담는다
    (각주·미주 표시는 hwpx-tomd 0.5.3부터 나온다).
    """
    bullets = bullets or {}
    note_heads = {}

    def read(p):
        """(글, 서식을 입힌 글, 인용 여부, 글머리 기호)"""
        bullet = bullets.get(p.get("paraPrIDRef"))
        for numbers in (True, False):
            runs = para_runs(p, charpr, mark_colors, italic, numbers)
            if numbers and note_heads.get(p):
                runs.insert(0, (note_heads[p] + " ", False, False, False))
            plain, ann, whole_italic = annotate(runs)
            if plain in shown or bullet and f"{bullet} {plain}" in shown:
                break
        return plain, ann, whole_italic and ann != plain, bullet

    names = sorted(
        (n for n in z.namelist() if re.fullmatch(r"Contents/section\d+\.xml", n)),
        key=lambda n: int(re.search(r"(\d+)", n).group(1)),
    )
    top_paras = []  # (plain, style_id, 글머리 기호)  최상위 문단 + 머리말(header ctrl) 문단, 읽기 순서
    all_style_text = defaultdict(set)  # style_id -> 모든 깊이의 (문단 텍스트, 글머리 기호)(삭제·간지 판정용)
    annots = []  # (plain, annotated, 문단 전체 기울임, 글머리 기호) 모든 문단, 문서 순서. 서식이 없으면 annotated == plain
    for name in names:
        raw = z.read(name)
        try:
            root = ET.fromstring(raw)
        except ET.ParseError:
            raw = re.sub(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", b"", raw)
            root = ET.fromstring(raw)
        order, heads = engine_order(root)
        note_heads.update(heads)
        # 최상위 문단: <hs:sec> 직속 <hp:p>
        for p in root.findall("hp:p", NS):
            plain, _, _, bullet = read(p)
            top_paras.append((plain, p.get("styleIDRef"), bullet))
            # 구역 머리말(header ctrl)의 문단: hwpx-tomd가 본문 자리에 한 번 내보낸다(부 제목 등)
            for hdr in p.findall("hp:run/hp:ctrl/hp:header", NS):
                for hp_ in hdr.iter(f"{{{NS['hp']}}}p"):
                    plain, _, _, bullet = read(hp_)
                    if plain:
                        top_paras.append((plain, hp_.get("styleIDRef"), bullet))
        # 모든 문단(중첩 포함)의 서식 주석. 서식 없는 문단도 넣어야 같은 글자의 다른 자리를 구별할 수 있다
        for p in order:
            plain, ann, quote, bullet = read(p)
            if plain:
                all_style_text[p.get("styleIDRef")].add((plain, bullet))
                annots.append((plain, ann, quote, bullet))
    return top_paras, annots, all_style_text


# ----------------------------------------------------------------------------
# Markdown 세그먼트 처리 (hwpx-tomd 출력 규칙과 대칭)
# ----------------------------------------------------------------------------
CELL_SPLIT = re.compile(r"(?<!\\) \| ")


def split_row(line: str):
    """'| a | b |' → ['a','b'] (셀 안 \\| 보존). 구분선·비표 줄은 None."""
    if not (line.startswith("| ") and line.endswith(" |")):
        return None
    inner = line[2:-2]
    return CELL_SPLIT.split(inner)


def join_row(cells) -> str:
    return "| " + " | ".join(cells) + " |"


def has_underline_markup(lines) -> bool:
    """hwpx_local_parse.py --underline 출력인지(`<u>` 구간 또는 `\\_` 빈칸)."""
    return any("<u>" in line or "\\_" in line for line in lines)


def _anchors(src, dst):
    """양쪽에 한 번씩만 나오는 글의 (src 위치, dst 위치) 가운데 순서가 어긋나지 않는 가장 긴 줄기."""
    cs, cd = Counter(src), Counter(dst)
    where = {t: i for i, t in enumerate(src) if cs[t] == 1 and cd.get(t) == 1}
    pairs = [(where[t], j) for j, t in enumerate(dst) if t in where]
    tails, back = [], []  # tails: 길이별 마지막 (src 위치, pairs 번호)
    for n, (i, _) in enumerate(pairs):
        k = bisect.bisect_left(tails, (i, -1))
        back.append(tails[k - 1][1] if k else None)
        tails[k:k + 1] = [(i, n)]
    out = []
    n = tails[-1][1] if tails else None
    while n is not None:
        out.append(pairs[n])
        n = back[n]
    return out[::-1]


def _segments(lines):
    """md의 조각을 읽기 순서로: (줄, 칸, 칸 안 번호, 글, 위 칸을 채운 복사본이면 그 조각 번호)."""
    segs = []
    above = {}  # (칸, 칸 안 번호) -> (칸 전체 글, 조각 번호). 표가 끝나면 비운다
    for li, line in enumerate(lines):
        cells = split_row(line)
        if cells is None:
            above = {}
            segs.append((li, None, 0, line, None))
            continue
        cur = {}
        for ci, cell in enumerate(cells):
            for pi, seg in enumerate(cell.split("<br>")):
                prev = above.get((ci, pi))
                copy_of = prev[1] if prev and prev[0] == cell else None
                cur[ci, pi] = (cell, len(segs))
                segs.append((li, ci, pi, seg.replace("\\|", "|"), copy_of))
        if not line.startswith("| --- "):
            above = cur
    return segs


def add_bullets(lines, top_paras, annots, all_style_text):
    """기호가 붙은 md면 글머리표 문단의 글 앞에 기호를 붙여, 조각과 정확히 같은 글로 만든다. 기호 항목은 떼고 돌려준다.

    hwpx-tomd는 0.5.4부터 자동 글머리표를 「• 항목」처럼 낸다. 기호를 붙인 글과 붙이지 않은 글 가운데 md의 조각과
    더 많이 맞는 쪽을 따른다.
    """
    segs = Counter(s[3] for s in _segments(lines) if s[4] is None)
    with_mark = lambda t, mark: f"{mark} {t}" if mark and t else t
    matched = lambda texts: sum((Counter(texts) & segs).values())
    if matched(with_mark(a[0], a[3]) for a in annots) <= matched(a[0] for a in annots):
        with_mark = lambda t, mark: t
    return ([(with_mark(t, mark), sid) for t, sid, mark in top_paras],
            [(with_mark(t, mark), with_mark(ann, mark), quote) for t, ann, quote, mark in annots],
            {sid: {with_mark(t, mark) for t, mark in texts} for sid, texts in all_style_text.items()})


def apply_annotations(lines, annots, report):
    """세그먼트(줄 / 셀 / 셀 내 <br> 조각)가 원문과 정확히 같을 때만 주석본으로 치환.

    같은 글이 어떤 자리에서는 취소선이고 다른 자리에서는 아니면 문서 순서로 짝을 찾는다. 짝을 확정할 수 없으면
    서식을 입히지 않고 보고한다(없는 취소선을 긋지 않는다).
    문단 전체가 기울임인 표 밖 줄은 인용 블록(`> *…*`)으로 만든다(면담 인용문의 들여쓰기).
    """
    variants = defaultdict(set)
    for plain, ann, quote in annots:
        variants[plain].add((ann, quote))
    segs = _segments(lines)
    src = [a[0] for a in annots]
    dst = [None if s[4] is not None else s[3] for s in segs]
    mixed = {t for t, v in variants.items() if len(v) > 1}
    chosen = {}
    unresolved = []
    if mixed & {t for t in dst if t}:
        anchors = [(-1, -1)] + _anchors(src, dst) + [(len(src), len(dst))]
        for (s0, d0), (s1, d1) in zip(anchors, anchors[1:]):
            here = defaultdict(list)
            for j in range(d0 + 1, d1):
                if dst[j] in mixed:
                    here[dst[j]].append(j)
            if not here:
                continue
            origin = defaultdict(list)
            for i in range(s0 + 1, s1):
                if src[i] in here:
                    origin[src[i]].append(annots[i][1:])
            for text, js in here.items():
                opts = origin[text]
                if opts and len(set(opts)) == 1:
                    opts = [opts[0]] * len(js)
                if len(opts) == len(js):
                    chosen.update(zip(js, opts))
                else:
                    unresolved += [(segs[j][0] + 1, text) for j in js]
    hit = Counter()
    done = []
    for n, (_, _, _, text, copy_of) in enumerate(segs):
        if copy_of is not None:
            pick = done[copy_of]
        elif text in mixed:
            pick = chosen.get(n)
        else:
            pick = next(iter(variants[text])) if text in variants else None
        if pick is not None and pick[0] == text:
            pick = None
        done.append(pick)
        if pick is not None:
            hit[text] += 1
    out = []
    n = 0
    for line in lines:
        cells = split_row(line)
        if cells is None:
            pick = done[n]
            n += 1
            out.append(line if pick is None else ("> " if pick[1] else "") + pick[0])
            continue
        new_cells = []
        for cell in cells:
            new_parts = []
            for seg in cell.split("<br>"):
                new_parts.append(seg if done[n] is None else done[n][0].replace("|", "\\|"))
                n += 1
            new_cells.append("<br>".join(new_parts))
        out.append(join_row(new_cells))
    styled = {p for p, v in variants.items() if any(a != p for a, _ in v)}
    report["annotation"] = {
        "unique_paragraphs": len(styled),
        "replaced_segments": sum(hit.values()),
        "mixed_texts": len(mixed),
        "unresolved": unresolved,
        "unmatched": [p for p in styled if p not in hit],
    }
    if unresolved:
        print(f"경고: 같은 글의 서식이 자리마다 다른데 자리를 확정하지 못해 서식을 뺀 조각 {len(unresolved)}개(줄 "
              + ", ".join(str(i) for i, _ in unresolved[:10]) + ")", file=sys.stderr)
    return out


def align_top_paragraphs(lines, top_paras, report):
    """최상위 문단을 md 비표 줄과 순차 정렬. 반환: {line_idx: style_id}."""
    idx_by_text = defaultdict(list)
    for i, line in enumerate(lines):
        if line and split_row(line) is None:
            idx_by_text[line].append(i)
    cursor = 0
    mapping = {}
    missed = []
    for plain, style in top_paras:
        if not plain:
            continue
        cands = [i for i in idx_by_text.get(plain, []) if i >= cursor]
        if not cands:
            missed.append(plain[:60])
            continue
        i = cands[0]
        mapping[i] = style
        cursor = i + 1
    report["alignment"] = {
        "top_paragraphs": sum(1 for p, _ in top_paras if p),
        "aligned": len(mapping),
        "missed_sample": missed[:30],
        "missed": len(missed),
    }
    return mapping


# ----------------------------------------------------------------------------
# PDF 쪽 정렬
# ----------------------------------------------------------------------------
def _page_record(p: int, t: str):
    nonempty = [l.strip() for l in t.split("\n") if l.strip()]
    last = nonempty[-1] if nonempty else ""
    # 바닥글 문구 뒤("… 안내자료   5")나 앞("50   단위학교 …")의 번호도 인쇄 쪽 번호로 인정
    m = re.search(r"(?:^|\s)(\d{1,4})$", last) or re.match(r"(\d{1,4})\s{2,}\S", last)
    printed = int(m.group(1)) if m else None
    return {"pdf": p, "printed": printed, "key": re.sub(r"[\W_]+", "", t)}


def pdf_pages(pdf_path: str):
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf_path], capture_output=True, text=True, check=True).stdout).group(1))
    # pdftotext를 한 번만 기동하고 \f(쪽 구분)로 나눈다. 쪽 수와 맞지 않으면 쪽별 호출로 되돌아간다.
    whole = subprocess.run(["pdftotext", "-layout", pdf_path, "-"], capture_output=True, text=True, check=True).stdout
    parts = whole.split("\f")
    if len(parts) == n + 1 and parts[-1] == "":
        # 쪽별 호출 결과는 끝에 \f가 붙어 있으므로 같은 문자열이 되도록 되붙인다
        return [_page_record(p, parts[p - 1] + "\f") for p in range(1, n + 1)]
    pages = []
    for p in range(1, n + 1):
        t = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), "-layout", pdf_path, "-"], capture_output=True, text=True, check=True).stdout
        pages.append(_page_record(p, t))
    return pages


def page_label(pg, label_fn=None):
    if label_fn:
        return label_fn(pg)
    return str(pg["printed"]) if pg["printed"] else f"pdf{pg['pdf']}"


_NONWORD_RX = re.compile(r"[\W_]+")
_SEG_STRIP_RX = re.compile(r"</?mark>|~~|^#+\s*")
_MARK_STRIP_RX = re.compile(r"</?mark>|~~")


def assign_pages(lines, pages, report, heading_idx=frozenset(), min_len=10, key_len=16, heading_min_len=5):
    """각 줄의 대표 세그먼트를 PDF 쪽 텍스트에서 찾아, 쪽 번호가 문서 순서대로 **단조 증가**하는
    가장 긴 정렬(LIS)을 고른다. 반환: [page_index or None].

    탐색창을 앞으로만 넓히는 방식은 반복 문구(같은 조사지가 학교급별로 4번 실리는 등)에
    한 번 걸려 앞으로 튀면 그 뒤 줄이 전부 못 붙는다. 전역 LIS는 후보를 모두 모아 놓고
    문서 순서와 가장 잘 맞는 조합을 고르므로 그런 오탐이 자연히 버려진다.
    """
    import bisect

    # 1) 줄마다 대표 키를 모은다
    items = []  # (line_idx, key, is_heading)
    for i, line in enumerate(lines):
        if not line or line.startswith("<!--") or line.startswith("| --- "):
            continue
        cells = split_row(line)
        seg = line
        if cells is not None:
            seg = max((c.split("<br>")[0] for c in cells), key=lambda c: len(_NONWORD_RX.sub("", c)), default="")
        is_heading = i in heading_idx
        seg = _SEG_STRIP_RX.sub("", seg)
        key = _NONWORD_RX.sub("", seg)
        if len(key) < (heading_min_len if is_heading else min_len):
            continue
        items.append((i, key[:key_len], is_heading))
    tried = len(items)
    # 2) 줄 수 x 쪽 수 전수 부분문자열 검색 대신, 키 길이별로 쪽마다 그 길이의 조각 집합을 만들어 한 번에 대조한다.
    #    쪽 번호는 쪽 순서대로 쌓이므로 오름차순이고, 쪽마다 한 번만 들어간다.
    keys_by_len = defaultdict(set)
    for _, key, _ in items:
        keys_by_len[len(key)].add(key)
    index = {}
    for klen, wanted in keys_by_len.items():
        for k, pg in enumerate(pages):
            kt = pg["key"]
            grams = {kt[x:x + klen] for x in range(len(kt) - klen + 1)}
            for g in grams & wanted:
                index.setdefault(g, []).append(k)
    cands = []  # (line_idx, [page_idx...])
    for i, key, is_heading in items:
        hits = index.get(key, [])
        # 제목은 자기 쪽(과 목차)에만 있어야 한다. 3쪽 넘게 나오는 제목 문구는 장 머리글·부록 옆 탭이라 위치
        # 신호가 아니다(인사관리 「□ 보조공학기기 신청 서식」이 옆 탭 때문에 113쪽으로 붙던 문제) — 뒤 본문에서 상속.
        if hits and len(hits) <= (3 if is_heading else 12):
            cands.append((i, hits))
    # LIS(비감소) over candidates: 각 줄은 후보를 내림차순으로 넣어 같은 줄이 두 번 쓰이지 않게 한다
    tails = []  # (page, node_id)
    tail_pages = []  # tails의 page만 병렬 유지(bisect용, 후보마다 리스트를 새로 만들지 않는다)
    nodes = []  # (line_idx, page, prev_node)
    for li, hits in cands:
        for pg in sorted(hits, reverse=True):
            pos = bisect.bisect_right(tail_pages, pg)
            prev = tails[pos - 1][1] if pos > 0 else -1
            nodes.append((li, pg, prev))
            nid = len(nodes) - 1
            if pos == len(tails):
                tails.append((pg, nid))
                tail_pages.append(pg)
            else:
                tails[pos] = (pg, nid)
                tail_pages[pos] = pg
    result = [None] * len(lines)
    found = 0
    nid = tails[-1][1] if tails else -1
    while nid >= 0:
        li, pg, prev = nodes[nid]
        result[li] = pg
        found += 1
        nid = prev
    # 2차: 빈 쪽 채우기. 1차 정렬이 건너뛴 쪽(앞뒤 정렬 쪽 사이에 비어 있는 쪽)만 대상으로, 그 창 안에서
    # 8자 조각 여러 개로 다시 찾는다. 서식·표 위주 쪽은 pdftotext -layout이 칸을 가로로 섞어 16자 연속 키가
    # 잡히지 않아 쪽이 통째로 빠졌다(인사관리 42쪽·최종보고서 직무분류표 53~79쪽, 3차 검수 28·30·34번).
    # 창 밖은 보지 않고, 앞뒤 정렬 쪽에는 한 조각도 없으면서 창 안 정확히 한 쪽에만 조각 과반이 맞을 때 채우므로
    # 1차 정렬의 단조 증가를 깨지 않는다. 제목 줄은 여기서 채우지 않는다(아래 상속 규칙).
    filled = 0
    next_assigned = [None] * len(lines)
    upcoming = None
    for i in range(len(lines) - 1, -1, -1):
        if result[i] is not None:
            upcoming = result[i]
        next_assigned[i] = upcoming
    cur = None
    dbg = os.environ.get("HWPX_ENRICH_DEBUG_RANGE")
    dbg_lo, dbg_hi = (int(x) for x in dbg.split("-")) if dbg else (0, -1)
    for i, line in enumerate(lines):
        if dbg_lo <= i + 1 <= dbg_hi:
            print(f"[gap-range] L{i + 1} result={pages[result[i]]['printed'] if result[i] is not None else None} cur={pages[cur]['printed'] if cur is not None else None} nxt={pages[next_assigned[i]]['printed'] if next_assigned[i] is not None else None} heading={i in heading_idx} | {line[:60]}", file=sys.stderr)
        if result[i] is not None:
            cur = result[i]
            continue
        if i in heading_idx or not line or line.startswith("<!--") or line.startswith("| --- "):
            continue
        nxt = next_assigned[i]
        if cur is None or nxt is None or nxt - cur < 2:
            continue
        cells = split_row(line)
        seg = line
        if cells is not None:
            seg = max((c.split("<br>")[0] for c in cells), key=lambda c: len(_NONWORD_RX.sub("", c)), default="")
        key = _NONWORD_RX.sub("", _MARK_STRIP_RX.sub("", seg))[:40]
        chunks = [key[k:k + 8] for k in range(0, len(key) - 7, 8)]
        if len(chunks) < 2:
            continue  # 16자 미만 줄은 이웃을 따른다
        score = lambda p: sum(c in pages[p]["key"] for c in chunks)
        scores = {p: score(p) for p in range(cur + 1, nxt)}
        best = max(scores.values())
        winners = [p for p, s in scores.items() if s == best]
        if os.environ.get("HWPX_ENRICH_DEBUG") and best:
            print(f"[gap] L{i + 1} cur={pages[cur]['printed']}({score(cur)}) nxt={pages[nxt]['printed']}({score(nxt)}) n={len(chunks)} scores={ {pages[p]['printed']: s for p, s in scores.items() if s} } | {line[:50]}", file=sys.stderr)
        # 창 안 한 쪽이 조각 과반을 갖고 앞뒤 정렬 쪽보다 뚜렷이 많이 맞을 때만(공통 문구 조각이 앞 쪽에도 있을 수 있다)
        if best >= (len(chunks) + 1) // 2 and len(winners) == 1 and best > score(cur) and best > score(nxt):
            result[i] = winners[0]
            cur = winners[0]
            filled += 1
    # 제목 줄은 자기 매칭이 없으면 바로 뒤 본문(같은 쪽일 가능성이 큼)의 쪽을 물려받는다
    for i, line in enumerate(lines):
        if i in heading_idx and result[i] is None:
            for j in range(i + 1, min(len(lines), i + 8)):
                if result[j] is not None:
                    result[i] = result[j]
                    break
    report["pages"] = {"lines_tried": tried, "candidates": len(cands), "lines_found": found, "gap_filled": filled,
                       "last_pdf_page": pages[max(r for r in result if r is not None)]["pdf"] if found else None}
    return result


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------
def parse_map(spec: str):
    out = {}
    for item in filter(None, (s.strip() for s in spec.split(","))):
        k, v = item.rsplit(":", 1)
        out[k.strip()] = int(v)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hwpx", required=True)
    ap.add_argument("--md", required=True, help="hwpx-tomd 출력 md")
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", help="JSON 보고서 경로")
    ap.add_argument("--pdf", help="인쇄 PDF(쪽 번호 정렬용, pdftotext 필요)")
    ap.add_argument("--heading", default="", help="'스타일명|ID:레벨,...' 예: '개요 2:2,개요 3:3'")
    ap.add_argument("--heading-regex", default="", help="'정규식:레벨;;정규식:레벨' 표 밖 줄에 적용. 레벨은 정수 또는 '+N'(직전 제목 기준 상대). "
                    "스타일 승격보다 우선하며, 끝이 ' 숫자'인 줄(목차 잔재)은 건너뛴다")
    ap.add_argument("--title-table", default="", help="'정규식:레벨' 칸 2개·1행 표의 첫 칸이 정규식에 맞으면 '첫칸. 둘째칸' 제목으로 승격(인쇄 책자의 제목 박스)")
    ap.add_argument("--part-title-style", default="", help="간지 제목 스타일명. 직전 H1의 꼬리와 같으면 삭제, 아니면 --part-title-level 제목")
    ap.add_argument("--part-title-level", type=int, default=2)
    ap.add_argument("--drop-style", default="", help="삭제할 스타일명|ID 목록(쉼표)")
    ap.add_argument("--drop-regex", default="", help="삭제할 최상위 줄 정규식(|로 이어 씀)")
    ap.add_argument("--drop-table-regex", default="", help="모든 셀이 이 정규식 또는 간지 텍스트에 걸리는 레이아웃 표 삭제")
    ap.add_argument("--mark-color", default="0000FF", help="<mark>로 감쌀 글자색 hex 목록(쉼표, # 없이)")
    ap.add_argument("--page-comment", default="<!-- p.{label} (pdf {pdf}) -->")
    ap.add_argument("--page-comment-every", action="store_true",
                    help="제목 앞뿐 아니라 쪽이 바뀐 뒤 처음 만나는 표 밖 본문 줄 앞에도 쪽 주석을 낸다(절 안 쪽 범위·쪽 한정 치환용)")
    ap.add_argument("--italic", action="store_true",
                    help="기울임 run을 *…*로, 문단 전체가 기울임인 표 밖 줄은 인용(> *…*)으로 낸다")
    ap.add_argument("--page-label-rule", default="", help="'lo-hi:prefix' 목록(쉼표). 예 '1-12:목차 ,13-24:Ⅰ-'")
    args = ap.parse_args()

    report = {}
    z = zipfile.ZipFile(args.hwpx)
    styles, charpr, bullets = read_header(z)
    name_to_id = defaultdict(list)
    for sid, nm in styles.items():
        name_to_id[nm].append(sid)

    def resolve(spec):
        ids = set()
        for k in filter(None, (s.strip() for s in spec.split(","))):
            ids.update(name_to_id.get(k, [k] if k.isdigit() else []))
        return ids

    heading_by_style = {}
    for k, lvl in parse_map(args.heading).items():
        for sid in (name_to_id.get(k) or ([k] if k.isdigit() else [])):
            heading_by_style[sid] = lvl
    drop_styles = resolve(args.drop_style)
    part_styles = resolve(args.part_title_style)
    mark_colors = {c.strip().upper() for c in args.mark_color.split(",") if c.strip()}
    heading_regex = []  # (regex, level:int | None, relative:int | None)
    if args.heading_regex:
        for item in args.heading_regex.split(";;"):
            rx, lvl = item.rsplit(":", 1)
            lvl = lvl.strip()
            if lvl.startswith("+"):
                heading_regex.append((re.compile(rx), None, int(lvl[1:])))
            else:
                heading_regex.append((re.compile(rx), int(lvl), None))
    title_table = None
    if args.title_table:
        rx, lvl = args.title_table.rsplit(":", 1)
        title_table = (re.compile(rx), int(lvl))
    drop_rx = re.compile(args.drop_regex) if args.drop_regex else None
    drop_tbl_rx = re.compile(args.drop_table_regex) if args.drop_table_regex else None

    lines = open(args.md, encoding="utf-8").read().split("\n")
    top_paras, annots, all_style_text = add_bullets(
        lines, *walk_sections(z, charpr, mark_colors, args.italic, bullets, {s[3] for s in _segments(lines)}))
    drop_texts = set()
    for sid in drop_styles:
        drop_texts |= all_style_text.get(sid, set())
    layout_texts = set(drop_texts)
    for sid in part_styles:
        layout_texts |= all_style_text.get(sid, set())
    if has_underline_markup(lines):
        print("경고: 입력 md에 밑줄 표기(<u>·\\_)가 있습니다. 그 줄은 원문 문단과 정확히 일치하지 않아 "
              "제목·서식 보강에서 빠집니다. 보강은 --underline 없이 만든 출력에 쓰세요.", file=sys.stderr)

    # 1) 최상위 문단 정렬 → 제목 승격·삭제
    style_at = align_top_paragraphs(lines, top_paras, report)
    heading_level = {}
    drop = set()
    last_h1 = ""
    promoted = Counter()
    for i in sorted(style_at):
        sid = style_at[i]
        line = lines[i]
        if sid in drop_styles:
            drop.add(i)
            continue
        if sid in part_styles:
            if last_h1 and last_h1.endswith(line):
                drop.add(i)
                continue
            heading_level[i] = args.part_title_level
            promoted[f"part:{styles.get(sid)}"] += 1
            continue
        if sid in heading_by_style:
            lvl = heading_by_style[sid]
            heading_level[i] = lvl
            promoted[styles.get(sid, sid)] += 1
            if lvl == 1:
                if line == last_h1:  # 구역 머리말(header ctrl) 재출력으로 같은 H1이 두 번 나온 것
                    del heading_level[i]
                    drop.add(i)
                    promoted["dropped-duplicate-h1"] += 1
                    continue
                last_h1 = line
    # 제목 역할 표(칸 2개·1행, 첫 칸 번호) → 제목 승격. 인쇄 책자는 절 제목을 표로 디자인한다.
    title_rows = {}  # line_idx(표 첫 행) -> 제목 텍스트
    if title_table:
        rx, lvl = title_table
        for i, line in enumerate(lines):
            cells = split_row(line)
            if cells is None or len(cells) != 2 or not rx.fullmatch(cells[0].strip()):
                continue
            if i + 1 >= len(lines) or not lines[i + 1].startswith("| --- "):
                continue
            if i + 2 < len(lines) and split_row(lines[i + 2]) is not None:
                continue  # 2행 이상이면 본문 표
            title = norm_ws(cells[1].replace("<br>", " "))
            if not title:
                continue
            title_rows[i] = f"{cells[0].strip()}. {title}"
            heading_level[i] = lvl
            drop.add(i + 1)
            promoted["title-table"] += 1
    # 간지 레이아웃 표(모든 셀이 간지 제목/번호)와 글상자 텍스트 줄 삭제
    i = 0
    while i < len(lines):
        cells = split_row(lines[i])
        if cells is None or i in title_rows:
            i += 1
            continue
        j = i
        block_cells = []
        while j < len(lines) and split_row(lines[j]) is not None:
            if not lines[j].startswith("| --- "):
                for c in split_row(lines[j]):
                    block_cells += [seg.strip() for seg in c.split("<br>")]  # 셀 안 줄바꿈 조각별 판정
            j += 1
        nonempty = [c for c in block_cells if c]
        if nonempty and all(c in layout_texts or (drop_tbl_rx and drop_tbl_rx.search(c)) for c in nonempty):
            drop.update(range(i, j))
            promoted["dropped-layout-table"] += 1
        i = j
    rel_source = {}
    for i, line in enumerate(lines):
        if i in drop or split_row(line) is not None or not line:
            continue
        if i not in heading_level:
            if line in drop_texts and i not in style_at:  # 짝이 확정된 문단은 자기 스타일로 이미 판정했다
                drop.add(i)
                continue
            if drop_rx and drop_rx.search(line):
                drop.add(i)
                continue
        if re.search(r"\s\d{1,3}$", line):  # '가. 개요 3' 같은 목차 잔재는 정규식 승격 대상이 아님
            continue
        for rx, lvl, rel in heading_regex:
            if rx.search(line):
                if rel is not None:  # 직전 제목(문서 순서) 기준 상대 수준. 앞에 제목이 없으면 2.
                    # H1(부 제목)은 부모로 삼지 않는다: 구역 머리말 재출력으로 본문 중간에 찍힌 H1이 있을 수 있다
                    prev_keys = [k for k in heading_level if k < i and heading_level[k] > 1]
                    if prev_keys:
                        k = max(prev_keys)
                        # 직전 제목이 같은 상대 규칙으로 승격된 것이면 형제(같은 수준)이지 자식이 아니다
                        lvl = heading_level[k] if rel_source.get(k) == rx.pattern else heading_level[k] + rel
                    else:
                        lvl = 2
                    rel_source[i] = rx.pattern
                if i in heading_level and heading_level[i] != lvl:
                    promoted["regex-override-style"] += 1
                heading_level[i] = min(6, lvl)
                promoted[f"regex:{rx.pattern}"] += 1
                break
    report["headings"] = dict(promoted)
    report["dropped_lines"] = len(drop)

    # 2) 서식 주석
    lines = apply_annotations(lines, annots, report)

    # 3) 쪽 정렬
    page_idx = None
    pages = None
    if args.pdf:
        pages = pdf_pages(args.pdf)
        page_idx = assign_pages(lines, pages, report, heading_idx=set(heading_level))
        rules = []
        for item in filter(None, (s.strip() for s in args.page_label_rule.split(","))):
            rng, prefix = item.split(":", 1)
            lo, hi = rng.split("-")
            rules.append((int(lo), int(hi), prefix))

        def label(pg):
            if not pg["printed"]:
                return f"pdf{pg['pdf']}"  # 접두 규칙은 인쇄 쪽 번호에만(「Ⅰ-pdf13」 같은 라벨 방지, 3층은 pdf 접두만 인식)
            base = str(pg["printed"])
            for lo, hi, prefix in rules:
                if lo <= pg["pdf"] <= hi:
                    return prefix + base
            return base

    # 4) 출력 조립
    out = []
    last_page_written = None
    cur_page = None
    for i, line in enumerate(lines):
        if i in drop:
            continue
        if page_idx is not None and page_idx[i] is not None:
            cur_page = page_idx[i]
        # 표 블록 안에는 주석을 넣지 않지만, 표의 첫 줄에서 쪽이 바뀌었으면 표 앞에 낸다
        # (쪽 머리에 오는 조사지 표지 표가 앞 쪽 구간에 묶이지 않게)
        table_start = split_row(line) is not None and not (out and split_row(out[-1]) is not None)
        if (args.page_comment_every and i not in heading_level and pages is not None
                and cur_page is not None and cur_page != last_page_written
                and line and not line.startswith("<!--") and (split_row(line) is None or table_start)):
            pg = pages[cur_page]
            if out and out[-1] != "":
                out.append("")
            out.append(args.page_comment.format(label=label(pg), pdf=pg["pdf"]))
            last_page_written = cur_page
        if i in heading_level:
            if pages is not None and cur_page is not None and cur_page != last_page_written:
                pg = pages[cur_page]
                out.append(args.page_comment.format(label=label(pg), pdf=pg["pdf"]))
                last_page_written = cur_page
            if out and out[-1] != "":
                out.append("")
            out.append("#" * heading_level[i] + " " + title_rows.get(i, line))
            out.append("")
            continue
        out.append(line)
    text = "\n".join(out)
    text = re.sub(r"\n{3,}", "\n\n", text)
    open(args.out, "w", encoding="utf-8").write(text)
    if args.report:
        json.dump(report, open(args.report, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if not isinstance(vv, list)}) for k, v in report.items()}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):  # Windows cp949 콘솔에서도 한글 출력이 깨지지 않게
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    main()
