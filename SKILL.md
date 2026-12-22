---
name: docparse
description: >
  적응형 문서 파싱 워크플로우. 문서를 사전 진단하여 최적의 파서 조합을 선택하고,
  Primary+Patch 방식으로 효율적으로 퓨전하여 최고 품질의 단일 마크다운을 생성.
  트리거: (1) 문서를 최고 품질로 파싱하고 싶을 때 (2) /docparse 명령 사용 시
  (3) 여러 파서 결과를 조합/퓨전하려 할 때 (4) PDF, 이미지, HWP, DOCX 등 문서에서
  텍스트를 추출할 때
metadata:
  version: "1.14.0"
---

# DocParse v3: 적응형 파싱 + Primary+Patch 퓨전

문서를 사전 진단 → 최적 파서 조합 선택 → Primary+Patch 퓨전으로 효율적 고품질 마크다운 생성. LlamaParse v2 (agentic 티어)가 medium~xlarge Primary.

## 사용법

```
/docparse                       # 현재 디렉토리에서 파일 자동 탐색
/docparse input.pdf             # 파일 지정
/docparse input.pdf --lang en   # 비한국어 문서
```

**인수 파싱**: 공백 분리 → `--lang <값>`을 언어 코드로 추출(기본 `ko`) → 나머지 첫 토큰을 파일 경로로 → 경로 없으면 현재 디렉토리에서 지원 확장자 자동 탐색(Glob).

## 패키지 구조

`~/.claude/skills/docparse` 심링크가 가리키는 폴더 하나가 스킬 전체다. 실행 시 이 경로를 `<스킬루트>`로 부른다. 폴더 밖 준비물(pip 패키지·Java·poppler·HWP 변환용 `hwpx-automation` 스킬)은 README 설치 절이 안내하고, 파서별 준비 상태는 `scripts/check_env.py`가 점검한다. <!-- sanitize: allow 설치 경로 안내 -->

### 파서 (`parsers/`)

| 스크립트 | 출력 | API | 비고 |
|---------|------|-----|------|
| `hwpx_local_parse.py` | `_hwpxlocal.md` | 없음 (로컬) | **HWPX 전용·무료·오프라인**. hwpx-tomd 패키지 엔진(글상자·tail·표 병합 보존, 자가검증 3종). `pip install hwpx-tomd` 필요. 단어/글자 recall 미달·마커 누락 경고면 출력 미작성(승격), 이미지 내 텍스트는 범위 밖(경고 후 출력 유지). HWP는 hwp2hwpx 변환 후 입력. 밑줄 빈칸이 있으면 밑줄 보존을 자동으로 켜 밑줄은 `<u>…</u>`, 빈칸은 `\_`(hwpx-tomd 0.5.0+, 장식 밑줄만이면 `--underline`으로 수동) |
| `xlsx_local_parse.py` | `_xlsxlocal.md` | 없음 (로컬) | **XLSX 전용·무료·오프라인·비-LLM**. 셀 값·병합 범위·숨김 상태가 파일에 명시된 포맷이라 파싱=읽기. openpyxl 추출 전체를 원시 XML 자체 해석과 값 멀티셋 교차 검증, 불일치·도형 텍스트박스 존재 시 출력 미작성. 병합은 앵커+범위 명시, 숨김 데이터 보존·고지, 미계산 수식은 원문 보존, 셀 주석은 개수 고지. 차트·이미지 내 텍스트는 범위 밖(경고) |
| `docx_local_parse.py` | `_docxlocal.md` | 없음 (로컬) | **DOCX 전용·무료·오프라인·비-LLM**. 본문 블록(헤딩·단락·표)을 문서 순서대로 추출, document.xml 전수 recall 토큰 대조 내장. 텍스트박스·필드·각주 등 python-docx 사각지대는 누락으로 드러나 즉시 거부(조용한 유실 차단). 수식(OMML)·심볼 글리프·중첩 표도 거부, 이미지 내 텍스트는 범위 밖(머리글 포함 집계·경고) |
| `pdfplumber_parse.py` | `_pdfplumber.md` | 없음 (로컬) | **괘선 표 PDF 전용(Tier 0)·무료·오프라인·비-LLM**. 격자 추출 + 좌표 재배치 양방향 자가검증(열 배정 오류·값 소실 검출) + PyMuPDF find_tables 교차 대조(서로 다른 PDF 추출 구현, 표 탐지 알고리즘 일부 공통 계보). PyMuPDF 필수, 없으면 출력 미작성. 빈 셀 보존, 환각·무단교정 구조적으로 없음. 병합 칸은 범위를 복원할 수 있으면 `rowspan`·`colspan` HTML 표로 낸다. 스캔(출력 0)·괘선 없는 표·복원되지 않는 병합은 범위 밖 |
| `upstage_parse.py` | `_upstage.md` | UPSTAGE_API_KEY | 노이즈 필터링 최강, 완전성 최고. header/footer/page_number로 제거한 텍스트는 표준 출력에 표본을 남긴다 |
| `gemini_parse.py` | `_gemini.md` | GEMINI_API_KEY | 기본 `gemini-4-hydrogen`(thinking 모델. `--model`로 교체, 최난도 판독은 `gemini-4-carbon`. 세대는 check-stack-updates가 감시). `--media-resolution ultra_high`로 작은 글자·수치표 이미지의 시각 토큰을 올린다(이미지 입력만). 텍스트 품질·체크박스·한글이름 최상이나 **장문에서 요약화 위험**. 기본 `thinking_level="low"`(요약화 방지·충실 전사), `--thinking`으로 켜면 체크박스·정밀 판독↑(소형 보조용). 출력이 토큰 한도에서 잘리면 저장하지 않는다. small(≤15p)만 Primary |
| `llamaparse_parse.py` | `_llamaparse.md` | LLAMAPARSE_API_KEY | **v2 agentic 기본**. 표 열 정확도·OCR 우수. 10크레딧/p(agentic_plus 25). `--pages 4,25-27`로 일부 쪽만(출력은 `_llamaparse_p4_25-27.md`), `--items`로 항목 좌표·쪽별 신뢰도를 `_llamaparse_items.json`(쪽 지정 시 `_llamaparse_p4_25-27_items.json`)에 함께 저장(`--confidence-high`는 정밀 채점). **쪽 신뢰도는 수치 정확성의 근거가 아니다**(오독 11칸인 쪽에 1.00). 이미지 수치표에서는 agentic_plus가 agentic보다 낫지 않았다 |
| `mistral_parse.py` | `_mistral.md` | MISTRAL_API_KEY | `mistral-ocr-latest`(현재 ocr-4 세대). 대용량 완전성 + **헤딩 구조 생성(ocr-4 신규)**, 교차 검증용. 노이즈·OCR 글자 드리프트·수기 과잉교정 잔존 |
| `opendataloader_parse.py` | `_opendataloader.md` | 없음 (로컬) | Java 필요, PDF 전용, 텍스트 레이어 필수 |
| `corepin_parse.py` | `_corepin.md` | COREPIN_API_KEY | AI3 OSS 엔진 라우터(텍스트PDF→opendataloader, HWP/HWPX→kordoc, Office→markitdown, **스캔→AI3 자체 OCR**) + 한국어 필터 SLM. 18종 단일 API, 장당 2원. **스캔 양식에서 표 구조 소실 검증됨** → Primary 부적합, 보조/비교용 |
| `cohere_parse.py` | `_cohere.md` | COHERE_API_KEY | `parse-v5.0`(Cohere Parse, 2.3B VLM·8,192 토큰). 마크다운 + HTML 표 + 이미지 설명. **한국어가 9개 안정 지원 언어에 포함**, $1.50/1,000쪽(트라이얼 키 월 1,000콜 무료). ⚠️ 엔드포인트가 **이미지만** 받아 PDF는 PyMuPDF 렌더 후 **쪽당 1회 호출**(쪽수=호출수=과금). 쪽당 출력이 8,192 토큰에 닿으면 잘릴 수 있어 근접 시 경고. **아직 실측 등급 없음** — 티어 배정 없이 후보로만 존재 |
| `openai_parse.py` | `_openai.md` | OPENAI_API_KEY | 기본 `gpt-5.6-terra`(GPT-5.6 계열 중간 티어. 대량·저비용은 `--model gpt-5.6-luna`, 최난도 스캔은 `gpt-5.6-sol`). **OpenAI에는 전용 파서·OCR 엔드포인트가 없어** Responses API에 PDF·이미지를 넣고 범용 멀티모달 모델이 마크다운을 쓰게 하는 방식이다(**실패 양상은 Gemini와 같은 계열** — 장문 요약화). 그래서 PDF를 기본 8쪽 구간으로 나눠 호출하고(`--pages-per-call`, PyMuPDF 필요) 구간 주석을 남긴다. `--effort`·`--detail`·`--verbosity` 조절 가능. Office(.docx·.pptx·.xlsx·.odt)도 받지만 **텍스트만 추출**되므로 로컬 결정론 파서가 거부·승격할 때의 후보다(HWPX는 미지원). **ODT는 로컬 파서가 없어 이 파서가 1순위**(공문 1건 실측: content.xml 문단 68개 전부 보존, 첫 줄에 meta.xml `dc:title` 안내문 혼입·빈 셀 `-` 채움·결재표 재배치 있음). 응답이 completed가 아니면(출력 상한 도달 등) 저장하지 않는다. **실측 등급은 ODT 1건뿐** — odt 티어 외에는 티어 배정 없이 후보로만 존재 |
| `anthropic_parse.py` | `_anthropic.md` (`--suffix 이름`이면 `_anthropic-이름.md`) | ANTHROPIC_API_KEY_DOCPARSE (없으면 ANTHROPIC_API_KEY) | 기본 `claude-opus-5-5`(대량·저비용은 `--model claude-sonnet-5-5`·`claude-haiku-5-5`, 최난도 판독은 `claude-fable-5-2`). **Anthropic에도 전용 파서·OCR 엔드포인트가 없어** Messages API에 PDF(document 블록)·이미지를 넣는 범용 LLM 방식이다(**실패 양상은 Gemini·OpenAI와 같은 계열** — 장문 요약화). PDF를 기본 8쪽 구간으로 나눠 호출하고(`--pages-per-call`, PyMuPDF 필요) 구간 주석을 남긴다. `--effort low|medium|high|xhigh|max`(기본 medium). 이미지는 긴 변 2,576px을 넘으면 API가 줄여서 보므로 작은 글자는 띠 조각으로 넣는다. 입력은 **PDF·이미지뿐**(Office·HWPX 미지원). 안전 분류기가 거절하면 서버 측 대체 모델이 처리하고 구간 주석에 그 모델을 남긴다(`--no-fallback`으로 끔). stop_reason이 end_turn이 아니면(절단·거부) 저장하지 않는다. **실측은 합성 스캔 3쪽 1건** — 티어 배정 없이 후보로만 존재 |
| `azure_parse.py` | `_azure.md` | AZURE_DOCINTEL_API_KEY_DOCPARSE + AZURE_DOCINTEL_ENDPOINT_DOCPARSE (없으면 DOCUMENTINTELLIGENCE_API_KEY + DOCUMENTINTELLIGENCE_ENDPOINT) | Azure Document Intelligence `prebuilt-layout`(REST `2024-11-30`, 마크다운 출력). **비-LLM OCR·레이아웃 엔진**이라 요약화가 없고 **단어별 confidence**를 준다(0.8 미만 단어를 표준 출력에 나열, `--json`으로 좌표·손글씨 판정까지 저장). 표는 `rowspan`·`colspan`을 가진 HTML 표, 쪽 경계는 `<!-- PageBreak -->`. `--high-res`(작은 글자·수치표, 추가 요금), `--pages`, `--locale`, `--model prebuilt-read`(글자만·저가). PDF·이미지(BMP·TIFF·HEIF 포함)·DOCX·XLSX·PPTX·HTML을 받되 Office·HTML은 문서 안 이미지를 보지 않고 add-on·`--pages`가 안 된다(HWPX 미지원). 한국어 인쇄체·손글씨 지원. S0 기준 layout $10/1,000쪽, read $1.50, 고해상도 +$6. ⚠️ **무료 F0는 문서의 처음 2쪽만 처리** — PDF·TIFF 쪽수와 처리 쪽수가 다르면 저장하지 않는다. 키와 엔드포인트는 같은 이름 짝에서만 고른다. **실측은 합성 스캔 3쪽 1건** — 후보 |
| `gvision_parse.py` | `_gvision.md` | GOOGLE_VISION_API_KEY **또는** GV_TOKEN+GV_PROJECT | **비-LLM OCR + 단어별 confidence**. 수기 손글씨 답안 등 오기 보존 critical 문서 전용. 자동교정·인명환각 없이 literal 추출, 저신뢰(<0.90) 단어를 페이지별로 표기 → 시각 판독 표적 자동 생성. PDF는 PyMuPDF로 렌더 후 페이지별 호출. 무료 1,000p/월. confidence calibration 실증. reading order·체크박스는 약점(v2 병행) |

### 스크립트 (`scripts/`)

| 스크립트 | 용도 |
|---------|------|
| `check_env.py` | 파서별 의존 패키지·API 키 준비 상태 + 키 발급 URL 점검 (첫 실행 시·읽기 전용) |
| `assess_document.py` | 문서 사전 진단 (페이지 수·텍스트 레이어·티어·파서 추천 JSON + `signals`(PUA 밀도·라틴 비율·표본 쪽·이미지 쪽 수와 유효 DPI) + `rule_hints`(진단만으로 걸린 tier-rules 절)) |
| `image_tables.py` | **이미지로 박힌 표**의 격자를 쪽마다 세고(파서의 표 누락 대조용) 판독용 조각(표 전체·머리글·머리글 붙인 행 띠)과 `manifest.json`을 만든다. 원본 해상도 렌더 뒤 Lanczos 확대만 쓴다. 값은 읽지 않는다 |
| `md_to_reading.py` | 표 조각을 파서에 넣어 나온 `pNNN.gXX.*_<파서>.md`에서 가장 큰 표를 골라 머리글·본문을 가르고 칸별 대조용 판독 JSON으로 묶는다(한 폴더에 여러 파서 출력이 있으면 `--suffix` 필수) |
| `cell_vote.py` | 독립 판독 2벌 이상을 **칸 단위로 대조**: 표기 정규화, 행·열 재정렬, 분류(계열을 넘는 전원 일치·과반만 확정. 한 계열만의 일치·동률·한 판독뿐인 칸·`?` 칸은 재확인), 숫자 혼동 쌍 표시, 재확인 대상 목록(JSON·CSV). `consensus`에 값이 있는 칸만 확정이다. 일치는 정답 보증이 아니다 |
| `compare_outputs.py` | 파서 출력 비교 (heading 갭·표 수·실제 글자 수·퓨전 전략 + 근거) |
| `normalize_odl.py` | ODL 출력 자동 정리 (페이지 구분자·이미지 표식 축약·h6 정규화·heading 승격·빈 줄 압축) |
| `generate_alt_text.py` | 시각장애인 접근성 alt text 자동 생성 (PyMuPDF + Gemini Vision, 한국어 상세화). 실패·미매핑 placeholder는 원문 유지 + 종료 코드 1 |
| `extract_vision_drafts.py` | 캐스케이드 ②단계: `_gvision.md`에서 페이지별 영어 드래프트(라틴 포함·한글 미포함 라인)+저신뢰 목록을 `draft_pNN.txt`로 추출. Claude repair 입력 |
| `hwpx_enrich.py` | HWPX 결정론 보강: hwpx-tomd 출력에 **개요 스타일→`#` 제목**, **취소선 `~~`·강조색 `<mark>`**(charPr), **인쇄 PDF 실제 쪽 `<!-- p.N -->`**(pdftotext 쪽 텍스트와 전역 LIS 정렬), 간지·머리말 잔재 삭제를 문단 단위 정확 일치로만 입힌다 |
| `odt_verify.py` | ODT 결과 검증: 원본 `content.xml` 문단을 출력과 전수 대조(누락·읽기 순서·중복·표 행 대응·머리행 표시·`meta.xml` 안내문 혼입). 띄어쓰기 차이·머리말·꼬리말·내장 이미지 미추출은 판정과 별개로 보고. 포함 비교라 짧은 문단(공백 뺀 6자 미만)은 순서·중복을 보지 않고, 머리행 표시는 ODT가 반복 머리행으로 지정한 표에만 붙는다. PASS 0, FAIL 1 |
| `make_odt_fixtures.py` | 공개 가능한 합성 ODT 회귀 자료 생성(실명·실제 기관 없음, 결정론적). 머리행·병합 셀 표, 공문 상하단·글상자·머리말, 이미지, 메타데이터 안내문 5종과 각 기준 마크다운 |
| `apply_corrections.py` | **정본 수정 목록 CSV** 적용기: 오탈자·개인정보·표기 정규화를 손으로 고치지 않고 CSV(문서·원본 쪽·원문·수정문·유형·처리·근거)로 적용·검증(원문 0회면 오류, 치환 후 잔존 검사, 모든 행을 적용한 최종 글에 수정문이 남았는지 사후 검사, 원본 쪽 자동 채움). 정본을 재생성해도 같은 CSV로 같은 결과 |

> **평가 도구는 `parser-eval` 스킬 소관**: 파서끼리 견주고 등급을 매기고 그 판정을 장부에 남기는 일, `score_transcription.py`(정본 대비 CER/WER 정량 채점)와 `diff_fidelity.py`(LLM ↔ OCR 발산 토큰 → 육안 판독 표적)는 그 스킬에 있다. ⚠️ **`parser-eval`은 저자 로컬 스킬이라 docparse와 함께 배포되지 않고, 모든 머신에 있지도 않다** — 없으면 두 스크립트를 쓰는 단계는 tier-rules에 적힌 대체 경로로 한다. 파싱 방법과 프롬프트는 docparse가 정본이다.

### 참조 (`references/`)

| 파일 | 트리거 |
|------|--------|
| `tier-rules.md` | 스캔/수기/시험지/합본 PDF 등 티어 외 보정 규칙이 필요할 때. **각 절의 `*근거:*` 줄이 그 규칙의 확신도(n=문서 수)를 말한다** — `n=1`·`미표기` 규칙이 이번 문서와 어긋나면 규칙 쪽을 먼저 의심한다 |
| `handwriting-cascade.md` | **손글씨 충실 전사 최고 방법**: Vision→Claude(Opus) 캐스케이드가 챔피언(정본 대조 ~98.2%). 모델 비교(단독: Opus>Sonnet +1.0%p / 캐스케이드: +0.3%p, Gemma·Haiku 탈락)·클린 repair 프롬프트·속도. 5-subset 정성 + 3반 토너먼트 CER/WER 정량 |
| `image-tables.md` | **표가 이미지로 박힌 문서의 수치표**(진단 `image_pages` 신호·스캔 수치표): 격자 세기·조각 만들기 → 계열이 다른 판독 4벌 이상 → 칸별 대조 → 갈린 칸만 재확인. 서브에이전트 판독 지시문 틀과 실측 수치 포함 |
| `hwpx.md` | HWPX·HWP 파일(`format`이 `hwpx`·`hwp`)일 때: 보강·하이브리드·Upstage 교차 조건·엔진 결함 처리·HWP 변환 |
| `handwriting-ocr-engines.md` | 손글씨 위주 스캔 문서 충실 전사용 OCR 엔진 선택(Vision·Azure·CLOVA·TrOCR·Tesseract 등 비교·언어·PII·비용) |
| `postprocess.md` | LlamaParse v2 후처리 정규식·ODL 자동 정리·Step 7 최종 노이즈 정리 |
| `gotchas.md` | 주의사항·에러 처리·설치. 파서가 실패하거나 결과가 이상할 때 |
| `fusion-prompt.md` | full fusion 상세 지침 (대규모 재작성 시) |
| `custom-prompts/accessible.txt` | `llamaparse_parse.py --instructions`에 주입할 접근성 우선 파싱 지시 |

## 파서별 특성 한눈 비교

| 파서 | 종합 | 완전성 | 텍스트 | Heading | 표 | 제한 |
|------|------|-------|--------|---------|----|------|
| **hwpx_local** (HWPX) | A | A+ (글자·마커 100%) | A | B (원문 구조 그대로) | A (cellAddr/cellSpan 그리드) | HWPX 전용, 이미지 내 텍스트 불가, 레이아웃은 근사 |
| **xlsx_local** (XLSX) | A (XLSX 한정) | A+ (원시 XML 대조 PASS 시) | A+ (literal, 환각 0) | F (미생성) | A+ (병합 범위 명시 보존) | XLSX 전용. 차트·이미지 내 텍스트 불가, 미계산 수식은 원문 표기 |
| **docx_local** (DOCX) | A (DOCX 한정) | A+ (전수 recall PASS 시) | A+ (literal, 환각 0) | A (헤딩 스타일 그대로) | A (셀 명시, 중첩 표 거부) | DOCX 전용. 텍스트박스·각주 있으면 거부(승격), 이미지 내 텍스트 불가 |
| **pdfplumber** (괘선 표) | A (대상 대역 한정) | A+ (셀 전수·빈 셀 보존) | A+ (literal, 환각 0) | F (미생성) | **A+ (자가검증·2엔진 교차 투표 PASS 시)** | 괘선+텍스트 레이어 전용. 스캔 출력 0, 병합 셀·괘선 없는 표 깨짐, 산문·헤딩 범위 밖 |
| **Upstage** | A | A+ (100%) | A | A | A- | 동기 100p 제한, 스캔 OCR 단어 분절 |
| **LlamaParse v2** | A | A | A | A+ | **A+** | 10크레딧/p, 스캔 수기 양식 열 이동 1건 |
| **OpenDataLoader** | A- | A+ (100%) | B+ | B (h6 경향) | A | PDF·텍스트 레이어 전용, 이미지 설명 없음 |
| **Mistral** | B+ | A+ (100%) | A- | **B+ (ocr-4 헤딩 생성)** | A- | 노이즈 후처리 필수, OCR 글자 드리프트, 수기 과잉교정 |
| **Gemini** (latest/thinking) | B-(≤15p) | 소형 A / **장문 요약화 F** | A+ | A+ | A+ 포맷 / C 스캔 열(시프트 잔존) | **장문 Primary 금지**(요약화), ≤15p만. 체크박스·한글이름 A(thinking ON 보조). 기본 `thinking_level="low"` |
| **Cohere Parse** (parse-v5.0) | 미평가 | 미평가 | 미평가 | 미평가 | 미평가 | **실측 0건.** 이 줄의 등급은 평가 전까지 비운다(공급사 주장 ParseBench 79.2 > Mistral OCR 4 74.5는 근거가 아니다). confidence 미제공. 입력 제약은 위 파서 표 |
| **OpenAI** (gpt-5.6) | 미평가 | 미평가 | 미평가 | 미평가 | 미평가 | **실측 0건.** 이 줄의 등급은 평가 전까지 비운다(공급사 벤치마크는 근거가 아니다). 전용 파서가 아닌 범용 LLM이라 **구조적으로 Gemini와 같은 요약화 위험**을 안고 있고, 쪽 구간 분할은 완화일 뿐 제거가 아니다. 입력 제약(Office는 텍스트만, HWPX 미지원)은 위 파서 표 |
| **Anthropic** (claude-opus-5-5) | 미평가 | 미평가 | 미평가 | 미평가 | 미평가 | **실측 1건(합성 스캔 3쪽: 본문·표 2개 전부 일치, 병합 칸은 값 반복으로 풀림).** 등급은 실문서 평가 전까지 비운다. 범용 LLM이라 **Gemini·OpenAI와 같은 요약화 위험**을 안고 있고 쪽 구간 분할은 완화일 뿐이다. 이미지 수치표 판독은 서브에이전트 실측(`image-tables.md`)이 있으나 이 파서 경로로는 미실측 |
| **Azure Document Intelligence** (prebuilt-layout) | 미평가 | 미평가 | 미평가 | 미평가 | 미평가 | **실측 1건(합성 스캔 3쪽: 병합 칸 표 구조까지 복원, 글자 오독 0).** 등급은 실문서 평가 전까지 비운다. 단어별 confidence 제공(Google Vision과 같은 용도). 자간이 넓은 숫자를 `2 0 2 6`처럼 띄어 읽은 사례 1건(gotchas) |
| **Google Vision** (수기) | A-(수기 전용) | A(손글씨) | **A (오기 보존)** | F(미생성) | C(미지원) | **단어별 confidence 제공(평균 0.95+, 저신뢰 ~7%·잘 calibrated)**. 수기 오기 보존·환각 0. reading order 흐트러짐·체크박스 판정 불안정·클라우드 PII |

## 실행 워크플로우

### Step 0: 환경 점검 (첫 실행 또는 키·의존성 의심 시)

```bash
python "<스킬루트>/scripts/check_env.py"
```

파서별 의존 패키지·API 키 준비 상태와 키 발급 URL을 한 번에 출력한다(읽기 전용, 아무것도 설치하지 않음). 처음 클론한 환경이거나 특정 파서가 키·패키지 누락으로 실패하면 먼저 실행해 무엇을 설치·설정할지 확인한다. 무료 로컬 파서(hwpx_local·pdfplumber·xlsx_local·docx_local·opendataloader)는 키 없이 바로 쓸 수 있다. 매 작업마다 필요한 절차는 아니므로, 환경이 준비된 뒤에는 건너뛴다.

### Step 0.5: 편집 원본 탐색 (PDF를 파싱하기 전에 반드시)

인쇄용·배포용 PDF를 받았으면 **같은 문서의 편집 원본(HWP·HWPX·DOCX·XLSX)이 옆 폴더·공유 드라이브·발주처에 있는지 먼저 찾는다.** <!-- sanitize: allow 일반 명사 --> 있으면 그 파일을 결정론 티어(hwpx·docx·xlsx)로 보내고 PDF는 쪽 번호·대조용으로만 쓴다. 편집 원본은 병합셀·표 경계·서식(취소선·글자색)·제목 수준이 XML에 명시돼 있어 LLM 파서의 3대 오류(병합셀 날조·열 밀림·쪽 경계 잘림)가 구조적으로 사라진다. 원본 보유 여부를 묻는 데 드는 비용은 회신 한 통이다.

### Step 1: 사전 진단

```bash
python "<스킬루트>/scripts/assess_document.py" "<파일경로>"
```

JSON에서 `tier`, `pages`, `has_text_layer`, `table_hint`, `format` 확인 → 티어별 파서 전략 결정. `table_hint: true`는 벡터 괘선 격자가 감지됐다는 뜻으로, 텍스트 레이어가 있으면 `recommended_parsers` 선두에 `pdfplumber`가 온다(Step 2 Tier 0). **텍스트 레이어가 없으면(스캔본) `tier`는 쪽수 티어보다 한 단계 위다**(12쪽 스캔본 → medium). `recommended_parsers`는 Step 2 기본 티어 표에 세 가지 보정을 더한 값이다: 스캔본은 ODL을 빼고 Upstage·Mistral(진단 티어 large 이상 = 16쪽 이상)을 더한다, `--lang`이 ko가 아니면 Mistral을 더한다, docx·xlsx는 로컬 파서 뒤에 승격 후보(upstage·llamaparse)를 붙인다. hwp·pptx·이미지는 표 밖 포맷이라 Upstage 계열을 추천한다(HWP는 `references/hwpx.md`대로 변환 후 진입). 표나 보정이 바뀌면 스크립트도 바꾼다.

`signals`는 결정론적으로 잴 수 있는 것만 담는다: `text_pages`(표본 쪽 중 텍스트가 있는 쪽 수. 표본은 앞 3쪽 + 문서 전체 분산 최대 12쪽), `pua_per_10k`(텍스트 레이어 1만 자당 PUA 코드포인트. ≥100이면 수식 시험지 규칙), `underline_runs`·`underline_blanks`(HWPX만: 밑줄 run 수와 그중 공백뿐인 run 수(기입용 빈칸 근사). 빈칸 후보가 있으면 자동 켜기 안내, 장식 밑줄만이면 `--underline` 힌트), `latin_ratio`(문자 중 라틴 비율. ≥0.5면 Mistral Primary 고려 조건), `image_pages`·`low_dpi_image_pages`·`image_dpi_median`(표본 쪽 중 큰 이미지가 쪽의 30% 이상을 덮는 쪽 수, 그중 유효 150DPI 미만 쪽 수, 유효 DPI 중앙값. **글자층이 있어도 표가 그림이면 `has_text_layer: true`·`table_hint: false`로 나오므로 이 신호가 유일한 단서다**). `rule_hints`는 **진단만으로 걸린** tier-rules 절 이름(또는 그 절의 요지 한 줄)이며, 비어 있다는 것은 "해당 없음"이 아니라 "진단으로는 판정할 수 없는 절이 남아 있다"는 뜻이다. 손글씨·합본·병합셀·인구통계 교차표는 Step 2 보정 규칙 목록에서 에이전트가 직접 판정한다.

### Step 2: 적응형 파서 선택

#### 기본 티어 표

| 티어 | 조건 | 파서 전략 | Primary |
|------|------|----------|---------|
| **t0** | PDF + 텍스트 레이어 + 괘선 격자(`table_hint`) + 목표 산출물이 표 데이터 | pdfplumber(로컬·무료) 우선, 자가검증·교차 투표 실패 시 아래 티어로 승격 | pdfplumber |
| **hwpx** | HWPX 파일 | hwpx_local(로컬·무료) 우선, 이미지·레이아웃 중요 시 Upstage 교차/대체 | hwpx_local |
| **xlsx** | XLSX 파일 | xlsx_local(로컬·무료) 우선, 검증 실패·차트 텍스트 중요 시 Upstage·LlamaParse | xlsx_local |
| **docx** | DOCX 파일 | docx_local(로컬·무료) 우선, 거부(텍스트박스·각주 등) 시 Upstage·LlamaParse | docx_local |
| **odt** | ODT 파일 | OpenAI 직접 입력(텍스트 보존 실측 1건) + Mistral 본문 교차(표 머리행 소실). Pandoc 단독 변환 금지(실제 공문에서 표·상하단, 합성 공문에서 글상자 누락), 결과를 `odt_verify.py`로 content.xml 문단과 전수 대조 | openai |
| **small** | PDF ≤15p | Gemini 단독 | Gemini |
| **medium** | PDF 16~60p | LlamaParse v2 + Upstage | LlamaParse v2 |
| **large** | PDF 61~100p | LlamaParse v2 + ODL | LlamaParse v2 |
| **xlarge** | PDF 101p+ | LlamaParse v2 + ODL | LlamaParse v2 |

small~xlarge의 쪽수는 텍스트 레이어가 있는 PDF 기준이다. 스캔본은 Step 1의 한 단계 올린 티어와 tier-rules 「텍스트 레이어 없음」 절을 따른다.

**Tier 0 (결정론 우선 게이트)**: `table_hint: true`(벡터 괘선 격자) + `has_text_layer: true`이고 **목표 산출물이 산문이 아니라 표 데이터**(시간표·명렬표·집계표·주간학습안내 등 행정 문서)면, 페이지 수 티어보다 먼저 `pdfplumber_parse.py`(로컬·무료·비-LLM)를 시도한다. 원본이 명시적일 때(그려진 격자 + 임베딩된 글자) LLM 추론은 순수한 하방 위험이기 때문이다. 격자↔좌표 자가검증과 PyMuPDF 교차 대조가 셀 위치까지 기계로 대조한다.

- **PASS**: 그대로 채택(`_fused_v3_pdfplumber.md`)하고 Step 5·6(무결성 게이트·교차 검증)을 생략한다. Step 7 최종 점검은 한다.
- **경고**(셀 불일치·미배정 단어·병합 의심 셀·교차 엔진 불일치·표 미검출): 파서가 출력 파일을 만들지 않으므로 기본 티어 표로 승격한다.
- 괘선 없는 정렬 표는 opt-in `--strategy text`로 시도할 수 있고, PASS의 의미는 "단어 보존 + 2엔진 구조 수렴"까지다.
- 검증 원리·적용 경계는 `references/tier-rules.md`의 "괘선 정형 표 PDF" 절.

**HWPX·HWP**: `format`이 `hwpx`·`hwp`면 `references/hwpx.md`를 읽는다(hwpx_local 우선 근거, 결정론 보강, 초안 HWP + 인쇄 PDF 하이브리드, Upstage 교차 조건, 엔진 결함 처리, HWP 변환).

**Office 로컬 티어 (XLSX·DOCX)**: XLSX·DOCX는 셀 값·병합 범위·헤딩 스타일이 파일 XML에 명시된 포맷이라 Tier 0 철학(원본이 명시적이면 LLM 추론은 하방 위험)이 그대로 적용된다. `xlsx_local_parse.py`(openpyxl + 원시 XML 값 멀티셋 교차 검증)·`docx_local_parse.py`(python-docx + document.xml 전수 recall 대조)를 먼저 쓰고, **PASS면 그대로 채택**(`_fused_v3_xlsxlocal.md`/`_fused_v3_docxlocal.md`, Step 5·6 생략, Step 7 최종 점검은 한다). 거부(검증 불일치·텍스트박스·각주·중첩 표) 시 Upstage·LlamaParse로 승격한다. 근거·경계는 tier-rules 「XLSX·DOCX」 절.

**ODT**: 로컬 파서가 없고, Mistral은 표 머리행을 빠뜨려 본문 텍스트 교차에만 쓸 수 있다. 표·구조의 검증 상대가 없으므로 **원본 `content.xml`의 비어 있지 않은 문단을 공백 정규화해 출력과 전수 대조**하고(`python <스킬루트>/scripts/odt_verify.py <원본.odt> <출력.md>`: 문단 내용·표 셀 대응·읽기 순서·중복·`dc:title` 안내문 혼입), PASS면 `_fused_v3_openai.md`로 채택한다. 이 대조가 Step 5·6을 대신하고 Step 9a의 "3종째 파서" 요구는 해당 없다(시각 판독이 필요하면 LibreOffice로 PDF 변환 뒤 Read). 빈 셀 `-` 채움·결재표 재배치는 대조로 잡히지 않으니 Step 7에서 보고, 보고에 "이미지" 줄이 있으면 이미지 내용을 따로 판독한다. 포함 비교라 짧은 문단(`끝.`·항목명)은 다른 글 속에 우연히 들어 있으면 누락·순서 어긋남을 놓칠 수 있다. 대조 게이트 자체는 합성 ODT 5종(`make_odt_fixtures.py`)으로 회귀 시험되지만 OpenAI 출력 품질 실측은 실제 공문 1건이다. 근거·경계는 tier-rules 「비PDF 문서 포맷별 파서 선택」 ODT 행.

**Primary 선택 원칙**: 자동화로 교정 불가능한 결함이 적은 파서를 Primary로. LlamaParse v2가 medium~xlarge 최적 (목차 정리, 표 열 정확, 노이즈 0건, LaTeX 0건). 크레딧 부족 시 ODL Primary + Upstage 교차검증으로 폴백(텍스트 레이어가 있을 때. 스캔본은 tier-rules 「텍스트 레이어 없음」). **Mistral ocr-4는 헤딩 구조를 생성해 텍스트PDF 폴백 Primary 후보**이나, 노이즈·OCR 글자 드리프트 후처리가 전제다(tier-rules 「Mistral ocr-4 헤딩 생성」).

**small 티어 Gemini 주의** (Gemini 규칙의 정본. 다른 문서의 Gemini 서술은 이 절을 따른다): 기본 모델 `gemini-4-hydrogen`은 thinking 모델이다(세대는 check-stack-updates가 감시. 종전 별칭 `gemini-flash-latest`는 폐지됐다). thinking이 켜지면 **장문(≳20p)에서 전사 대신 요약으로 빠져** 본문을 조용히 버리고 완결 문서처럼 위장한다(근거는 gotchas.md). `gemini_parse.py`는 이를 막기 위해 **기본 `thinking_level="low"` + `max_output_tokens=65536`**으로 충실 전사한다. **Gemini를 장문 Primary로 쓰지 말 것**(small ≤15p만). 단 thinking을 최소화하면 수기 자필 체크박스 판독이 약해지므로, 체크박스·한글이름 등 정밀 판독이 필요한 **보조 패치**에는 `gemini_parse.py <파일> --thinking`으로 켜서 별도 호출한다.

#### 보정 규칙 (티어 결정 후 적용)

`references/tier-rules.md`의 판정 절 전부다. **한 문서가 여러 절에 동시에 걸리는 것이 정상**이며, 충돌은 tier-rules 첫머리의 「규칙 우선순위」로 푼다(포맷 게이트 > 금지 > 필수 추가 > 권장). 아래 목록을 위에서 아래로 훑어 **절마다 「적용 / 해당 없음」을 판정하고 Step 8 요약에 적용된 절만 이름으로 적는다**(적지 않은 절은 판정하지 않은 것이 아니라 해당 없음으로 판정한 것이어야 한다). `assess_document.py`의 `rule_hints`가 자동으로 잡아 주는 절은 ◇ 표시.

- ◇ 괘선 정형 표 PDF + 목표 산출물이 표 데이터 (Tier 0: pdfplumber 결정론 우선)
- XLSX·DOCX (Office 로컬 결정론 파서) — 기본 티어 표의 해당 행
- ◇ 텍스트 레이어 없음 (스캔/이미지 PDF: 진단이 쪽수 티어를 한 단계 올린다). ◇ 부분 스캔 의심(표본 일부만 텍스트)
- ◇ 이미지로 박힌 수치표 (글자층은 있는데 표가 그림. 저해상도면 먼저 고지: 절차는 `references/image-tables.md`)
- ◇ 영어 비율 ≥50% / 정형화 양식 (Mistral Primary 고려 조건) + Mistral ocr-4 헤딩 생성(폴백 Primary)
- Mistral 추가 조건 (Primary↔보조 불일치·비한국어·스캔 16쪽 이상) + ◇ 비한국어 문서 조건 정밀화(`--lang`≠ko)
- 크레딧 부족 시 폴백 (ODL Primary + Upstage)
- ◇ ODL Primary 채택 전 본문 숫자 검증 (텍스트 레이어 있어도)
- 인쇄용 책자 PDF의 여러 쪽에 걸친 표·병합셀
- 학술/연구 보고서 (v2 헤딩 위계 불안정)
- 스캔 문서 + 표에 숫자 데이터 (신청서·양식·집계표)
- 스캔 문서 + 인쇄체 표 (의무기록 검사결과 등)
- 인쇄체 다중 인구통계 교차표 (이미지로만 존재: Google Vision 우선)
- 동일 양식 다수 합본 PDF
- 손글씨 위주 스캔 문서 (충실 전사 critical: 4단계 파이프라인·Vision→Claude 캐스케이드·신원 필드·학생 답안 합본)
- 시험지·고사 원안·평가지 (옵션 텍스트 critical) + ◇ 수식이 있는 시험지(PUA 밀도 ≥100: LlamaParse v2 유일 Primary)
- has_text_layer: true인데 pdftotext만 한글을 못 뽑는 경우 (스캔으로 오판 금지)
- ◇ ≤20p 소형 PDF (PDF 시각 판독 = ground truth)
- 비PDF 포맷 (PPTX·이미지·호환성 매트릭스. HWP·HWPX 절차는 `references/hwpx.md`)
- 의무기록·법률문서·계약서 (정확성 critical, 페이지 티어 무관 3자 교차: 「텍스트 레이어 없음」 절 말미. 포맷 게이트 PASS 채택이면 해당 없음: 「규칙 우선순위」)

### Step 3: 파서 실행

선택된 파서만 병렬 실행. 제한 시간은 xlarge 600초, 그 외 300초. `< /dev/null`로 대화형 프롬프트 방지. `--lang`이 ko가 아니면 `llamaparse_parse.py`(`--lang <코드>`)·`gvision_parse.py`(`--lang <코드>,ko` 쉼표 목록)에도 넘긴다.

**실행 계약**: **Step 4로 넘어가기 전에 종료 코드 0과 출력 파일의 존재·내용을 함께 확인**한다. 오류·빈 결과·검증 실패·부분 결과(Gemini 토큰 절단, Upstage 배치 누락, Mistral 쪽수 불일치, Vision 페이지 호출 실패·전 쪽 빈 결과)는 실패로 처리한다. LlamaParse·Mistral OCR은 `--help`·`-h`를 키·SDK 없이 종료 코드 0으로 표시하며, LlamaParse의 `--credits` 단독 조회와 자동 탐색에서 모두 건너뛴 경우도 출력 없이 0이다. 잘못된 인자는 2, 입력·처리 실패는 1이다. 두 파서는 입력 검증을 통과해 처리할 때 같은 이름의 이전 출력을 지우며, 인자·준비 단계에서 실패하면 이전 파일이 남을 수 있다. **비정상 종료된 실행의 출력 파일은 사용하지 않는다.**

아래 예시는 bash(Git Bash·Linux) 기준이다.

- **macOS**: `timeout` 명령이 없어 그대로 치면 exit 127로 파서가 실행조차 되지 않는다. coreutils의 `gtimeout`이 있으면 `timeout`을 그것으로 바꾸고, 없으면 `timeout N`을 빼고 실행한 뒤 제한 시간을 넘긴 파서는 수동으로 끈다.
- **PowerShell**: `timeout`·`< /dev/null`·`&`·`wait`가 없으므로 `$null | python ...`으로 stdin을 닫고, 병렬은 `Start-Job`/`Start-Process -Wait` 또는 순차 실행으로 대체한다.

```bash
# medium 티어 예
timeout 300 python <스킬루트>/parsers/llamaparse_parse.py "<파일경로>" < /dev/null &
timeout 300 python <스킬루트>/parsers/upstage_parse.py "<파일경로>" < /dev/null &
wait
```

```bash
# xlarge 티어 예
timeout 600 python <스킬루트>/parsers/llamaparse_parse.py "<파일경로>" < /dev/null &
timeout 300 python <스킬루트>/parsers/opendataloader_parse.py "<파일경로>" < /dev/null &
wait
```

```bash
# t0 티어 예 (괘선 표 PDF, 로컬·무료·1초 내외. PASS/경고를 표준 출력으로 보고)
timeout 300 python <스킬루트>/parsers/pdfplumber_parse.py "<파일경로>" < /dev/null
# 괘선 없는 정렬 표(opt-in): text 전략 + 2엔진 교차 투표
timeout 300 python <스킬루트>/parsers/pdfplumber_parse.py "<파일경로>" --strategy text < /dev/null
```

```bash
# xlsx·docx 티어 예 (로컬·무료. PASS/거부를 표준 출력으로 보고)
timeout 300 python <스킬루트>/parsers/xlsx_local_parse.py "<파일.xlsx>" < /dev/null
timeout 300 python <스킬루트>/parsers/docx_local_parse.py "<파일.docx>" < /dev/null
```

```bash
# hwpx 티어 예 (로컬·무료 우선; 긴 지문이 셀 안에 있으면 --cell-br)
timeout 300 python <스킬루트>/parsers/hwpx_local_parse.py "<파일.hwpx>" < /dev/null
# 밑줄 빈칸이 있으면 밑줄 보존이 자동으로 켜진다. 장식 밑줄만인데 의미가 있으면 --underline
# 이미지 경고·recall 경고가 뜨거나 레이아웃이 중요하면 Upstage로 교차검증
timeout 300 python <스킬루트>/parsers/upstage_parse.py "<파일.hwpx>" < /dev/null
```

**접근성 우선 파싱** (장애인 안내자료·시각장애인 사용자 문서)에서는 `--instructions <스킬루트>/references/custom-prompts/accessible.txt`를 붙여 v2 `agentic_options.custom_prompt`를 주입한다. **옵션명은 `--instructions` 단 하나뿐**이며, 다른 이름(`--custom-prompt-file`, `--prompt` 등)은 API 요청 전에 인자 오류로 거부한다. 지시 파일은 비어 있지 않은 UTF-8 파일이어야 하며 `agentic`·`agentic_plus` 티어에서 적용된다.

### Step 4: Primary base 생성

**최종 산출 파일명 규칙** (fused에 어느 파서를 통합했는지 파일명으로 드러낸다):

- 최종 fused 파일은 `<파일명>_fused_v3_<파서조합>.md`다.
- `<파서조합>`은 **실제로 이 결과물에 내용이 반영된 파서만** Primary부터 나열하고 `+`로 잇는다. 단순 대조만 하고 텍스트를 병합하지 않은 파서는 넣지 않는다(파일명이 곧 "무엇을 합쳤는가"의 기록이므로).
- 파서 토큰은 개별 출력 접미사와 같다: `llamaparse`·`upstage`·`gemini`·`mistral`·`opendataloader`·`hwpxlocal`·`pdfplumber`·`xlsxlocal`·`docxlocal`·`corepin`·`gvision`·`cohere`·`openai`·`anthropic`·`azure`. <!-- sanitize: allow 파서 토큰 gemini -->
- 예: LlamaParse Primary에 Upstage heading·메타데이터를 패치하면 `_fused_v3_llamaparse+upstage.md`, Mistral 단독 채택이면 `_fused_v3_mistral.md`, hwpx_local 단독이면 `_fused_v3_hwpxlocal.md`.
- **Primary base를 만들 때는 Primary 파서명만 붙이고, Step 6에서 보조 파서 내용을 실제로 반영할 때마다 파일명에 `+<파서>`를 덧붙여 rename한다.**

#### LlamaParse v2 Primary

```bash
cp "<파일명>_llamaparse.md" "<파일명>_fused_v3_llamaparse.md"
```

텍스트 위주 문서(법률·논문·보고서)는 이미지 placeholder만 정리하면 즉시 퓨전 진입 가능. **인쇄용 책자·다이어그램 풍부 문서**(인포그래픽·챕터 표지·헤더 inline 아이콘 등)는 `references/postprocess.md`의 v2 후처리 7가지 패턴 적용.

⚠️ **이미지 placeholder는 단순 제거 금지**: 학술 보고서에서도 본문 정보 다이어그램이 1~2건 섞여 있음. `generate_alt_text.py`로 한국어 풍부 alt를 먼저 생성한 뒤, 표지·로고·디자인 라벨은 제거하고 **본문 정보 다이어그램은 `(이미지: <alt>)` 형태로 inline 보존**.

```bash
python <스킬루트>/scripts/generate_alt_text.py \
    --pdf "<파일>.pdf" --markdown "<파일>_llamaparse.md" \
    --output "<파일>_with_alt.md" --map "_work-docparse/<파일>_alt_map.json"
```

생성된 alt를 검토하여 본문 다이어그램만 fused에 inline 삽입. 표지·로고는 제거.

#### ODL Primary (폴백)

```bash
python <스킬루트>/scripts/normalize_odl.py "<odl_output.md>" "<파일명>_fused_v3_opendataloader.md"
```

자동 처리 항목 상세는 `references/postprocess.md` 참조. 이미지 placeholder는 지우지 않고 `(이미지: alt)`/`(이미지)` 표식으로 남기므로, 위 LlamaParse 항목과 같은 기준(본문 다이어그램 보존·장식 제거)으로 Step 7에서 정리한다.

⚠️ **ODL Primary 채택 전 본문 숫자 검증 필수** (텍스트 레이어 있어도): 출판 임베딩 폰트의 글리프 매핑이 깨져 ODL이 본문 숫자/특수문자를 전부 누락하는 경우 존재. 본문 첫 문단 1~2개 숫자를 v2/Upstage와 즉시 대조. 누락 확인 시 ODL Primary 폐기. 상세는 `references/tier-rules.md`.

### Step 5: 데이터 무결성 게이트

Primary 선정 직후, LLM 교차 검증 전에 반드시 실행. **표에 숫자 데이터가 있는 문서에서는 생략 불가.** 단 로컬 결정론 파서(Tier 0·XLSX·DOCX·HWPX)의 PASS를 그대로 채택한 경우와 ODT의 `content.xml` 전수 대조 PASS는 그 검증이 이 게이트를 대신하므로 해당 없다.

1. **산술 검증**: 모든 표의 숫자 행 합계 검증 (`개별항목 합 == 소계` 등). 비용 0.
2. **불일치 발견 시**: 보조 파서에서 해당 표 숫자를 추출하여 셀 단위 대조. 포맷이 지저분해도 숫자 값 자체는 추출 가능("포맷 품질 ≠ 데이터 정확도").
3. **셀 위치 비교 (가장 중요, 생략 불가)**: 산술 검증과 무관하게 **항상** 수행. 합계가 맞아도 카테고리가 뒤바뀔 수 있음. 2파서 일치 시 채택, 불일치 시 3번째 파서로 다수결. **스캔 수기 양식의 표 숫자에서는 Gemini·LlamaParse v2를 투표에서 제외**하고 Upstage·Mistral만 쓴다(열 이동 기록, tier-rules 「스캔 문서 + 표에 숫자 데이터」). 그 둘이 갈리면 세 번째 표는 해당 쪽 시각 판독이다.
4. **불일치 해소 불가 시**: 3자 교차 검증용 추가 파서 실행 (Mistral. 이미 투표에 들었으면 시각 판독).
5. **표가 이미지인 문서**: 위 1~4를 파서 출력끼리 눈으로 견주지 않고 `references/image-tables.md` 절차(표 조각 → 계열이 다른 판독 4벌 이상 → `cell_vote.py`)로 한다. 쪽별 격자 수(`image_tables.py`)를 파서의 표 수와 견주어 통째로 빠진 표부터 찾는다.

⚠️ **산술 검증만으로는 열 이동을 탐지할 수 없다.** Step 5.3 셀 위치 비교가 유일한 방어선.

### Step 6: LLM 교차 검증 및 패치

**6a. heading 갭 패치**

```bash
python <스킬루트>/scripts/compare_outputs.py "<primary.md>" "<upstage.md>"
```

갭 있는 heading 구간만 Upstage에서 읽어 Edit으로 삽입.

**6b. 텍스트·숫자 교차 검증**

현재 fused 파일(`_fused_v3_<파서조합>.md`)의 대표 구간 3~5곳(시작부·중간부·표 밀집 구간·끝부분)을 보조 파서 출력과 비교. 보조 파서가 더 정확하면 교체, 둘 다 다르고 판단 불가하면 Mistral 추가(이미 들었으면 시각 판독). **LlamaParse v2 메타데이터 생략 경향** (출력자·전자서명자·원본대조필 등 행정 메타데이터)은 Upstage에서 보완. **보조 파서의 텍스트를 실제로 반영(교체·패치)했다면, 파일명의 `<파서조합>`에 그 파서를 `+<파서>`로 추가해 rename한다**(Step 4 명명 규칙).

**6c. 표 데이터 정합성**

표에 숫자 데이터가 있는 문서는 **필수**. Step 5에서 1건이라도 불일치가 나왔으면 Mistral 추가 실행으로 3자 교차(이미 들었으면 시각 판독).

### Step 7: 최종 노이즈 정리

최종 fused 파일(`_fused_v3_<파서조합>.md`) 최종 점검. **원본 오탈자를 임의로 고치지 않는다**: LLM 파서가 조용히 교정해 놓은 표기(「스레기통→쓰레기통」「구측→구축」)는 3자 대조로 원문으로 되돌리고, 교정이 필요하면 `apply_corrections.py`의 수정 목록 CSV를 거친다. OCR 아티팩트(`一`, `□`), 페이지 경계 고아 줄, 중복 heading, 환각 텍스트, 이미지 placeholder 잔재, Upstage OCR 단어 분절, HTML 체크박스 아티팩트, 반복 페이지 푸터 등. 상세 체크리스트는 `references/postprocess.md` Step 7 절.

### Step 8: 출력 및 정리

**원칙**: 최종 결과물(`_fused_v3_<파서조합>.md`)은 작업 폴더에 남기고, 그 전까지의 부산물(개별 파서 출력)은 `_work-docparse/` 하위 폴더로 격리한다. 폴더명은 출처(docparse) + 성격(work=중간 작업물)을 드러내며, hwpx-automation 스킬의 `_work-hwpx-automation/`과 접미사 규칙이 통일된다.

1. `[파일명]_fused_v3_<파서조합>.md`로 작업 폴더에 저장(파서조합 명명 규칙은 Step 4 참조). **저장 직전, 파일명의 파서 목록이 실제로 내용이 반영된 파서와 일치하는지 확인한다**(Primary만 쓰고 보조 파서를 반영했는데 rename을 빠뜨리지 않도록).
2. 대화에 요약 출력: 페이지 수·티어·사용 파서·실패/타임아웃 파서(종료 코드)·**적용된 보정 규칙 절 이름**(Step 2 목록 기준)·퓨전 방식·자동화 교정 항목 수·LLM 교차 검증 결과·최종 줄 수·표 개수 + **Step 9의 두 결과**(추가 교차검증 실행/불필요와 근거, 규칙 문서 반영 내역).
3. 개별 파서 출력을 `_work-docparse/` 하위 폴더로 이동:

```bash
mkdir -p "<파일 디렉토리>/_work-docparse"
mv "<파일명>_llamaparse.md" "<파일명>_upstage.md" "<파일 디렉토리>/_work-docparse/"
# 사용된 경우 _gemini.md, _mistral.md, _opendataloader.md, _hwpxlocal.md, _pdfplumber.md,
# _xlsxlocal.md, _docxlocal.md, _gvision.md, _corepin.md, _cohere.md, _openai.md, _anthropic.md, _azure.md(.json), _with_alt.md도 이동
# (로컬 티어 단독 채택이면 그 출력을 _fused_v3_<토큰>.md로 채택)
```

### Step 9: 사후 절차: 추가 교차검증 검토 + 학습 반영 (생략 불가)

fused 산출로 작업이 끝나지 않는다. 매 파싱 작업의 끝에 아래 두 절차를 수행하고, 그 결과를 Step 8의 요약 출력에 한 줄씩 포함한다.

**9a. 추가 파서 교차검증 필요성 검토.** 다음 중 하나라도 해당하면 추가 파서(주로 Mistral, 상황에 따라 ODL·Gemini)를 실행해 3자 투표로 종결한다. 해당이 없으면 "추가 교차검증: 불필요"와 근거를 요약에 명시한다.

| 트리거 | 추가 파서 | 근거 |
|--------|----------|------|
| 2자 파서 간 불일치 쟁점이 미해소로 남음 (날짜·고유명사·정답 등) | Mistral (또는 PDF 시각 판독) | 2:1 다수결 + 원본 확인으로 종결. 쟁점을 fused에 "[OCR 불확실]"로 남긴 채 끝내지 않는다 |
| 비한국어·혼합 언어 자료 | Mistral | tier-rules "비한국어 조건 정밀화" 참조: 스캔+라틴계 외국어는 1급, 텍스트 레이어 한국어 혼합은 투표용 |
| 정확성 critical(시험지·법률·의무기록)인데 2종 이하로 파싱함(로컬 결정론 파서 PASS 채택·ODT content.xml 대조 PASS는 제외) | 3종째 파서 | tier-rules의 3자 교차 원칙 |
| 보고서 부록에 전례 없는 **새 문서 유형** | 1종 추가 | 파서 성능 데이터 수집 겸 실행(부록 신설 재료) |
| LLM·OCR 파서 출력에서 원본 자체 오타 의심 표기를 발견 | 1종 추가 또는 시각 판독 | 3자 일치 시 "원본 오타 확정"으로 기록 가능 |

**9b. 학습 반영.** 검증으로 재사용 가능한 새 패턴을 발견하면 해당 규칙 문서에 즉시 반영해, 다음 작업이 같은 시행착오를 반복하지 않게 한다:

1. **티어 선택·파서 전략을 바꾸는 발견** → `references/tier-rules.md` 갱신 + SKILL.md 파서 비교표 반영.
2. **후처리·노이즈 정리 패턴** → `references/postprocess.md`.
3. **함정·에러 처리** → `references/gotchas.md`.

발견의 크기에 따라 새 규칙을 추가하거나 기존 항목에 사례를 덧붙인다. 사용자에게 영향이 있는 변경은 `CHANGELOG.md`에 날짜 항목으로 기록하고 SKILL.md `metadata.version`을 올린다(동작 변경 minor, 표현 patch).

## 환경 변수

| 변수 | 필수 여부 | 비고 |
|------|----------|------|
| `LLAMAPARSE_API_KEY` | **medium 이상** (Primary) | LlamaParse v2 agentic. 10크레딧/p |
| `UPSTAGE_API_KEY` | medium·스캔본 (교차검증), HWPX·Office 승격 | 완전성·메타데이터 보완 |
| `GEMINI_API_KEY` | small 티어 / alt text 생성 | ≤15p Primary 또는 generate_alt_text.py |
| `MISTRAL_API_KEY` | 조건부 (불일치·비한국어·스캔 16쪽 이상) | 3자 교차 검증용 |
| `COREPIN_API_KEY` | 조건부 (HWP 네이티브·한국어 문서 비교) | Corepin 통합 문서 파서 |
| `GOOGLE_VISION_API_KEY` | 조건부 (수기 손글씨 답안) | Vision 파서 인증(API 키). 또는 `GV_TOKEN`(=`gcloud auth print-access-token`)+`GV_PROJECT`. Vision API 활성화 필요 |
| `COHERE_API_KEY`·`OPENAI_API_KEY`·`ANTHROPIC_API_KEY_DOCPARSE`·`AZURE_DOCINTEL_API_KEY_DOCPARSE`+`AZURE_DOCINTEL_ENDPOINT_DOCPARSE` | 후보 파서 비교 실행 시 | 등급 미평가 후보. Anthropic·Azure는 파서 전용 이름을 먼저 읽고 없으면 표준 이름(`ANTHROPIC_API_KEY`, `DOCUMENTINTELLIGENCE_API_KEY`+`DOCUMENTINTELLIGENCE_ENDPOINT`)을 쓴다 |
| Java Runtime | large 이상 (ODL), HWP 변환 | OpenDataLoader·hwp2hwpx용 |

변수 목록의 정본은 `.env.example`, 준비 상태 점검은 `scripts/check_env.py`(Step 0).

## 변경 이력

`CHANGELOG.md` (저장소 루트)
