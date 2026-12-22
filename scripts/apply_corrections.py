#!/usr/bin/env python3
"""정본 수정 목록(CSV)을 마크다운 정본에 적용하고 결과를 검증한다.

원본과 달라지는 모든 변경(오탈자 교정·개인정보 삭제·표기 정규화)은 손으로 고치지 않고
이 CSV를 거친다. CSV가 곧 「수정 목록」이며, 정본을 재생성해도 같은 CSV를 다시 적용하면
같은 결과가 나온다(재현성).

CSV 열(UTF-8 BOM, 첫 줄 머리글):
  문서, 원본 쪽, 원문, 수정문, 유형, 처리, 근거, 비고
  - 유형: 오탈자 / 개인정보 / 표기 정규화 / 원본 결함 / 법령 갱신 / 확인 필요
  - 처리: 적용 → 원문을 수정문으로 치환 / 기록만 → 치환하지 않고 목록에만 남김
  - 원본 쪽: 비워 두면 --pdf(원본 PDF)로 채운다

사용:
  python apply_corrections.py --csv "정본 수정 목록.csv" --doc "2023 최종보고서" --in enriched.md --out final.md [--pdf 원본.pdf] [--write-pages]

검증: 처리=적용 행은 원문이 입력에 1회 이상 있어야 하며(0회면 오류 종료), 치환 후 원문이
남아 있지 않아야 한다. 치환 건수는 표준출력에 행별로 보고한다.

치환 범위(2026-08-31): 입력 마크다운에 `hwpx_enrich.py`가 넣은 쪽 주석(`<!-- p.N ... -->`)이
있고 행의 「원본 쪽」이 채워져 있으면 **그 쪽 구간 안에서만** 치환한다(종전에는 쪽을 읽고도
문서 전체를 바꿔, 5쪽의 오인식 `2025`를 고치려다 다른 쪽의 진짜 `2025`까지 바꿨다).
숫자가 아닌 라벨 주석(`p.pdf15`·`p.Ⅰ-5`)은 경계가 아니라 그 쪽 본문이 앞 숫자 쪽 구간에 속하고,
원본 쪽 칸의 `pdfN` 값은 범위 지정에 쓰지 않는다. 쪽 주석이 없거나 원본 쪽이 비어 있으면 전역 치환이며, 그때 원문이 2회 이상 맞으면
「표기 정규화」 유형이 아닌 한 경고를 낸다. 「85, 87 외」처럼 줄인 쪽 목록은 범위로 쓰지 않고 전역 치환한다.
쪽을 지정한 행의 원문이 지정 쪽 밖에도 있으면 경고한다.

사후 검사(2026-12-23): 모든 행을 적용한 최종 글에 각 행의 수정문이 남아 있고 원문이 되살아나지 않았는지
확인한다. 하나라도 어긋나면 파일을 쓰지 않고 오류로 끝난다. 행별 로그의 「적용 ×N」은 그 행을 처리한 순간의
건수일 뿐이라, 뒤 행이 앞 행의 수정을 되돌려도 드러나지 않기 때문이다.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys

COLS = ["문서", "원본 쪽", "원문", "수정문", "유형", "처리", "근거", "비고"]
PAGE_MARK = re.compile(r"<!--\s*p\.(\d+)\b[^>]*-->")


def split_by_page(text: str):
    """쪽 주석 기준 구간 목록 [(쪽 번호 또는 None, 구간 문자열), ...]. 주석이 없으면 None.

    숫자로 시작하는 쪽 주석만 경계다. 숫자가 아닌 라벨(`p.pdf15`·`p.Ⅰ-5`·`p.목차 5`)은 경계로 보지 않아
    그 쪽 본문은 앞 숫자 쪽 구간에 속한다(주석 없는 쪽과 같다).
    """
    marks = list(PAGE_MARK.finditer(text))
    if not marks:
        return None
    segments = [(None, text[:marks[0].start()])]
    for k, m in enumerate(marks):
        end = marks[k + 1].start() if k + 1 < len(marks) else len(text)
        segments.append((int(m.group(1)), text[m.start():end]))
    return segments


def replace_in_pages(segments, pages_wanted, src, dst):
    """지정 쪽 구간에서만 치환. (새 구간 목록, 치환 횟수)

    쪽 주석은 쪽이 바뀐 뒤 처음 만나는 줄 앞에만 붙으므로, 한 구간은 자기 쪽부터 다음
    주석 쪽 직전까지를 덮는다(표 한 덩어리가 여러 쪽에 걸치면 그 안의 쪽은 주석이 없다).
    원본 쪽이 그 범위 안에 들면 같은 구간으로 본다.
    """
    def run(inclusive: bool):
        count = 0
        out = []
        for k, (page, seg) in enumerate(segments):
            nxt = next((pg for pg, _ in segments[k + 1:] if pg is not None), None)
            covered = page is not None and any(
                (page <= w and (nxt is None or (w <= nxt if inclusive else w < nxt))) for w in pages_wanted
            )
            if covered and src in seg:
                count += seg.count(src)
                seg = seg.replace(src, dst)
            out.append((page, seg))
        return out, count

    # 1차: 자기 쪽부터 다음 주석 쪽 직전까지. 0회면 2차: 다음 주석 쪽까지 포함(경계 쪽 머리에 오는 표는
    # 앞 구간에 묶여 있다). 처음부터 포함하면 원문이 두 구간에 다 있을 때 앞 쪽까지 바뀐다(리뷰 P1).
    out, count = run(False)
    if count == 0:
        out, count = run(True)
    return out, count


def printed_pages(page_field: str) -> set[int]:
    """「원본 쪽」 칸에서 범위 지정에 쓸 인쇄 쪽 번호.

    `pdf7`은 인쇄 쪽 번호가 없는 쪽의 PDF 순번이라 <!-- p.N --> 라벨과 다른 좌표계다.
    인쇄 쪽 번호(순수 숫자)만 범위 지정에 쓰고, pdf 접두 값은 전역 경로로 보낸다.
    """
    return {int(n) for n in re.findall(r"(?<![A-Za-z\d])\d+", page_field)}


def lost_corrections(text: str, log: list[dict]) -> list[str]:
    """최종 글에서 사라진 수정. log는 적용 순서대로 쌓은 행별 기록이다.

    src_left·dst_seen은 그 행을 적용한 직후의 원문·수정문 출현 수다. 뒤 행이 이 행의 수정문을 다시
    고치거나 원문과 같은 글자를 새로 넣는 것은 정상이므로 그만큼은 빼고 센다.
    """
    problems = []
    for i, row in enumerate(log):
        src, dst = row["src"], row["dst"]
        variants, consumed, reintroduced = {dst}, 0, 0
        for later in log[i + 1:]:
            consumed += sum(later["src"].count(v) * later["n"] for v in variants if v and v != later["src"])
            variants |= {v.replace(later["src"], later["dst"]) for v in variants if later["src"] in v}
            reintroduced += later["dst"].count(src) * later["n"]
        found = sum(text.count(v) for v in variants if v)
        if "" not in variants and found < row["dst_seen"] - consumed:
            problems.append(f"최종 글에 수정문 {found}회(적용 직후 {row['dst_seen']}회): {src!r} → {dst!r}")
        if text.count(src) > row["src_left"] + reintroduced:
            problems.append(f"최종 글에 원문이 되살아남 {text.count(src)}회(적용 직후 {row['src_left']}회): {src!r}")
    return problems


def load_pages(pdf: str):
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, check=True).stdout).group(1))
    pages = []
    for p in range(1, n + 1):
        t = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
        nonempty = [l.strip() for l in t.split("\n") if l.strip()]
        last = nonempty[-1] if nonempty else ""
        pages.append({"pdf": p, "printed": int(last) if re.fullmatch(r"\d{1,4}", last) else None, "key": re.sub(r"[\W_]+", "", t)})
    return pages


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--doc", required=True, help="CSV '문서' 열과 일치하는 행만 적용")
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pdf", help="원본 쪽 자동 채움용 PDF")
    ap.add_argument("--write-pages", action="store_true", help="채운 원본 쪽을 CSV에 다시 쓴다")
    args = ap.parse_args()

    with open(args.csv, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    missing = [c for c in COLS if rows and c not in rows[0]]
    if missing:
        sys.exit(f"CSV 열 누락: {missing}")
    if not any(r["문서"] == args.doc for r in rows):
        sys.exit(f"오류: CSV에 문서 {args.doc!r}인 행이 없음")
    bad = [(k, r["처리"]) for k, r in enumerate(rows, 1)
           if r["문서"] == args.doc and r["처리"].strip() not in ("적용", "기록만")]
    if bad:
        sys.exit(f"오류: 「처리」는 적용·기록만 중 하나여야 함(행 번호, 값): {bad}")

    text = open(args.inp, encoding="utf-8").read()
    pages = load_pages(args.pdf) if args.pdf else None
    errors = []
    warnings = []
    applied = 0
    log = []

    def record(n):
        log.append({"src": src, "dst": dst, "n": n, "src_left": text.count(src),
                    "dst_seen": text.count(dst) if dst else 0})

    for r in rows:
        if r["문서"] != args.doc:
            continue
        src, dst = r["원문"], r["수정문"]
        cnt = text.count(src) if src else 0
        if pages is not None and not r["원본 쪽"].strip() and src:
            key = re.sub(r"[\W_]+", "", src)
            hits = [pg for pg in pages if key and key in pg["key"]]
            if hits:
                r["원본 쪽"] = ", ".join(str(pg["printed"] or f"pdf{pg['pdf']}") for pg in hits[:8]) + (" 외" if len(hits) > 8 else "")
        if r["처리"].strip() != "적용":
            print(f"[기록만] {r['유형']} | {src[:40]!r} (본문 {cnt}회)")
            continue
        if cnt == 0:
            errors.append(f"원문 없음: {src!r}")
            continue
        page_field = (r["원본 쪽"] or "").strip()
        # 「1, 2 외」는 줄인 목록이라 범위가 아니다. 적힌 쪽만 고치면 나머지가 조용히 남는다.
        wanted = set() if page_field.endswith("외") else printed_pages(page_field)
        # 쪽 구간은 매번 지금의 글에서 새로 만든다. 처음 나눈 구간을 재사용하면 그사이의 전역 치환이 사라진다.
        segments = split_by_page(text) if wanted else None
        if segments is not None:
            segments, n_scoped = replace_in_pages(segments, wanted, src, dst)
            text = "".join(seg for _, seg in segments)
            if n_scoped == 0:
                errors.append(f"지정 쪽 {sorted(wanted)}에 원문 없음(본문 다른 곳 {cnt}회): {src!r}")
                continue
            applied += n_scoped
            record(n_scoped)
            outside = log[-1]["src_left"] - dst.count(src) * n_scoped
            if outside > 0:
                warnings.append(f"지정 쪽 밖에 원문 {outside}회 남음(쪽 {sorted(wanted)}): {src!r}")
            print(f"[적용·쪽 {sorted(wanted)}] {r['유형']} | {src!r} → {dst!r} ×{n_scoped}")
            continue
        if cnt > 1 and r["유형"].strip() != "표기 정규화":
            warnings.append(f"전역 치환 {cnt}회({r['유형']}): {src!r} — 쪽 주석이 없거나 원본 쪽이 비어 범위를 좁히지 못함")
        text = text.replace(src, dst)
        applied += cnt
        record(cnt)
        print(f"[적용] {r['유형']} | {src!r} → {dst!r} ×{cnt}")
        if dst and src in dst:
            continue
        if src in text:
            errors.append(f"치환 후 잔존: {src!r}")
    errors.extend(lost_corrections(text, log))
    for w in warnings:
        print("경고:", w, file=sys.stderr)
    if errors:
        for e in errors:
            print("오류:", e, file=sys.stderr)
        sys.exit(1)
    open(args.out, "w", encoding="utf-8").write(text)
    print(f"완료: {applied}건 치환 → {args.out}")
    if args.write_pages:
        with open(args.csv, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            w.writeheader()
            w.writerows({c: r.get(c, "") for c in COLS} for r in rows)


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):  # Windows cp949 콘솔에서도 한글 출력이 깨지지 않게
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    main()
