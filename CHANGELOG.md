# 변경 이력

이 프로젝트의 주요 변경 사항을 버전별로 정리합니다. 형식은 [Keep a Changelog](https://keepachangelog.com/ko/1.0.0/)를 따릅니다.

## 2026-12-25

### 수정 (1.18.0: 번호가 든 문단에서 서식이 빠지고, 같은 글의 서식이 옆 표로 넘어가던 결함)
- `scripts/hwpx_enrich.py`: 각주·미주 표시(「1)」)와 표·그림의 자동 번호(「<표 3>」의 3)는 `hwpx-tomd`가 문단의 글에 끼워 넣는다. 스크립트는 번호가 빠진 글로 짝을 찾아 그 문단의 제목·취소선·글자색이 빠졌다. 엔진과 같은 규칙으로 번호를 끼운 글을 만들어 찾는다. 번호를 내지 않던 옛 출력(0.5.2까지의 각주)은 종전대로 번호 없는 글로 찾는다.
- 같은 글이 여러 번 나오면 앞뒤 글의 차례로 자리를 가리는데, 파일의 차례와 엔진의 차례가 네 곳에서 달랐다(표 아래 제목, 칸 속의 표, 칸 안의 각주 글, 표 뒤에 이어 친 글). 그래서 칸 속에 표가 있으면 바깥 칸의 취소선이 안쪽 표로 넘어가기도 했다. 엔진이 글을 내는 걸음을 그대로 따라 차례를 얻는다. 회귀 시험 8건.
- 실제 문서에서 차례가 어긋난 글이 안내서 세 권에서 35개가 0개로, 554쪽 보고서에서 7개가 1개로 줄었다. 미주 46개가 든 한컴 저장 문서에서는 자리를 찾은 최상위 문단이 49개에서 161개가 됐다. 이 문서들의 출력은 모두 종전과 같다.
- `--cell-br` 없이 만든 md에서는 「자리를 확정하지 못함」 보고가 늘 수 있다(보고서에서 6건이 24건). 한 줄로 이어진 칸의 글이 다른 표의 한 문단과 우연히 같을 때 그 문단의 서식을 빌려 오지 않게 된 결과다.
- `requirements.txt`: `hwpx-tomd` 하한을 0.5.5로 올렸다. 0.5.3과 0.5.4는 한컴이 저장한 파일의 각주 번호를 틀리게 낸다.

### 수정 (1.17.0: 한컴이 저장한 HWPX에서 멀쩡한 글자를 취소선으로 읽던 결함)
- `scripts/hwpx_enrich.py`: 한컴은 취소선이 없는 글자에도 `<hh:strikeout shape="3D">`를 적는데, `NONE`이 아니면 모두 취소선으로 읽었다. 3D 계열 네 가지(`3D`, `REV3D`, `THICK3D`, `THICKREV3D`)를 취소선에서 뺐다. 회귀 시험 4건.
- 554쪽 보고서의 한컴 저장본에서 취소선 글자가 282,489자(전체의 3분의 2)에서 86자가 됐다. 인쇄 PDF에 가로선이 그어진 86자와 같고, 서식 표시는 `hwp2hwpx` 변환본의 결과와 모든 줄에서 같다. 실제 문서에서 본 것은 `3D`뿐이고 나머지 셋은 공개 구현 `rhwp`의 실측과 판정을 따랐다.
- `references/hwpx.md`: 한컴 변환본의 취소선을 쓰지 말라던 안내를 지웠다. 틀린 것은 한컴 파일이 아니라 이 스크립트의 판정이었다.
- 한컴이 저장한 HWPX에 `hwpx_enrich.py`를 쓴 종전 출력은 다시 만든다.

## 2026-12-24

### 수정 (1.16.0: 자동 글머리표가 붙은 문단에서 서식이 빠지던 결함)
- `scripts/hwpx_enrich.py`: `hwpx-tomd` 0.5.4부터 자동 글머리표의 기호가 문단 앞에 붙는데(「• 항목」), 조각이 원문 문단과 정확히 같을 때만 짝을 찾아서 그 문단의 제목·취소선·글자색·인용이 오류 없이 빠졌다. 엔진과 같은 규칙으로 `header.xml`에서 기호를 읽고, 기호를 붙인 글과 붙이지 않은 글 가운데 md와 더 많이 맞는 쪽으로 짝을 찾는다. 그래서 기호가 없는 옛 출력에도 맞는다. 회귀 시험 11건.
- 실무 문서 5개에서 옛 출력과 새 출력에 입혀진 서식의 수와 자리가 같은 것을 확인했다.
- `--heading-regex`·`--drop-regex`·`--title-table`은 md에 보이는 글에 그대로 적용한다. 줄 앞(`^`)을 짚는 정규식을 글머리표 문단에 쓰려면 기호까지 적는다.

## 2026-12-23

### 수정 (1.15.1: 잘못된 입력을 정상으로 처리하던 자리)
- `scripts/apply_corrections.py`: 「처리」 값이 「적용」·「기록만」이 아니거나 `--doc`에 맞는 행이 하나도 없으면 오류로 끝난다. 종전에는 0건을 적용하고 성공으로 끝났다.
- `scripts/hwpx_enrich.py`·`scripts/apply_corrections.py`: `pdfinfo`·`pdftotext`가 실패하면 빈 쪽으로 진행하지 않고 멈춘다.
- `scripts/hwpx_enrich.py`: 삭제 스타일 문구와 글자가 같다는 이유로, 짝이 확정된 일반 문단까지 지우던 결함을 고쳤다. 회귀 시험 1건(수정 목록).

### 수정 (1.15.0: 취소선·글자색이 같은 글의 다른 자리로 번지던 결함)
- `scripts/hwpx_enrich.py`: 취소선·강조색·기울임을 글자만으로 찾아 입혀, 한 자리에서 취소선인 문구가 문서 안 모든 자리에서 취소선이 됐다. 서식이 자리마다 다른 글은 원본과 출력에 한 번씩만 나오는 글을 기준점으로 삼아 문서 순서로 짝을 찾는다. 짝을 확정하지 못하면 서식을 빼고 줄 번호를 경고한다.
- 554쪽 보고서에서 PDF의 가로선·글자색과 대조한 결과, 취소선은 217자(PDF 83자)에서 83자로 정확히 맞았고, 파란색은 13,514자(PDF 9,038자)에서 9,086자가 됐다. 남은 차이는 PDF에서만 검은 숫자다. 회귀 시험 3건.
- 병합 칸 경계가 어긋난 자리의 가짜 행은 `hwpx-tomd` 0.5.2에서 고쳤다.

### 수정 (1.14.0: 수정 목록 적용이 앞선 수정을 되돌리던 결함)
- `scripts/apply_corrections.py`: 쪽을 지정한 행을 처리할 때마다 처음에 나눠 둔 쪽 구간으로 글을 다시 만들어, 그 앞의 전역 치환이 모두 사라졌다. 로그에는 「적용 ×1」로 남아 드러나지 않았다. 쪽 구간을 매번 지금의 글에서 새로 만든다.
- 원본 쪽이 「85, 87 외」처럼 줄인 목록이면 적힌 쪽만 고치고 나머지를 조용히 남겼다. 줄인 목록은 범위로 쓰지 않고 전역 치환한다.
- 쪽을 지정한 행의 원문이 지정 쪽 밖에도 있으면 경고한다.
- 사후 검사를 넣었다. 모든 행을 적용한 최종 글에 수정문이 남아 있고 원문이 되살아나지 않았는지 확인하고, 어긋나면 파일을 쓰지 않고 오류로 끝난다. 회귀 시험 6건.

## 2026-11-26

### 문서 (1.13.1: HWPX 그림 수치 판독 절차)
- `references/hwpx.md`: HWPX 안 차트·인포그래픽의 수치는 Upstage 출력을 그대로 쓰지 않고, `BinData` 원본 이미지를 꺼내 직접 판독한 뒤 Upstage와 맞춰 보도록 적었다. 실문서 1건에서 Upstage가 차트 하나를 빠뜨리고 범례를 열로 잘못 세운 사례가 근거다.

## 2026-11-24

### 변경 (1.13.0: Tier 0 점선 칸막이 차단, 조각 머리글 보강, 후처리 성능)
- `parsers/pdfplumber_parse.py`: 칸 안을 세로로 지나는 작은 도형 줄(채움 사각형이나 짧은 선분으로 그린 점선 칸막이) 양쪽에 낱말이 있으면 출력하지 않는다. 두 엔진이 모두 선으로 보지 못해 두 열이 합쳐진 표가 교차 대조를 통과하던 틈이다(합성 36가지 조합이 통과에서 실패로 바뀜). 장식 무늬를 뺀 재시도에서도 뺀 무늬 안에 3pt 이하로 이어진 도형 줄이 표 안에 있으면 재시도를 버린다.
- `parsers/pdfplumber_parse.py`: 굵은 괘선의 양쪽 가장자리나 대시 끝이 만든 내용 없는 얇은 행·열을 출력에서 접는다. 교차 대조는 접기 전 격자로 한다. 기준은 표 안 가장 작은 낱말 높이와 15pt 가운데 작은 쪽이다. 실문서 111개의 표 1,535개에 적용해 71개 표에서 75줄이 접혔고 값과 행·열 배정이 바뀐 표는 없었다.
- `scripts/image_tables.py`: 행 간격으로 머리글을 못 정한 격자는 병합 머리글 아래 짧은 선이 이어지다 처음 나오는 전폭선을 머리글 끝으로 본다. 63쪽 카탈로그에서 추정 없는 격자가 15개에서 8개로 줄었고, 격자 111개의 위치·행·열과 기존 추정 96개는 그대로다. 90도 돌려 놓인 쪽(`/Rotate` 90·270)의 이미지는 가로·세로 배율을 맞바꿔 원본 화소와 1:1로 렌더한다.
- `scripts/cell_vote.py`: 정규화를 격자당 한 번으로 모으고 정규식 사전 컴파일, ASCII 빠른 경로, 문자열 캐시를 넣었다. 합성 60격자(133,380칸, 3벌)에서 994ms가 371ms로 줄었고(2.68배) 출력은 35,203건 비교에서 모두 같았다.
- `scripts/hwpx_enrich.py`: 쪽 배정의 줄 수 × 쪽 수 전수 검색을 쪽별 조각 색인으로 바꾸고(6,000줄/300쪽 376ms → 31~43ms), `pdftotext`를 한 번만 불러 쪽 구분 문자로 나눈다(쪽 수가 다르면 쪽별 호출로 되돌아감, 554쪽 PDF 8.29초 → 0.94초). 합성 19건과 실제 PDF 8개에서 결과가 같았다. 실제 PDF·HWPX 쌍으로는 재지 않았다.
- 문서: `CLAUDE.md`·`AGENTS.md`를 더하고 `PROGRESS.md`·`README.md`를 현재 상태에 맞췄다.

## 2026-11-16

### 추가 (1.12.0: Anthropic·Azure Document Intelligence 파서)
- `parsers/anthropic_parse.py`: Claude Messages API로 PDF·이미지를 마크다운으로 옮긴다. 기본 모델 `claude-opus-5-5`, `--effort`(기본 medium), PDF 쪽 구간 분할(`--pages-per-call`, 기본 8), 스트리밍 수신, 서버 측 거부 대체(`--no-fallback`으로 끔, 대체 모델은 구간 주석에 남김), `--suffix`(같은 파일을 모델을 바꿔 여러 벌 판독할 때 출력 이름을 나눔). 요청은 `api.anthropic.com`으로 고정한다(`ANTHROPIC_BASE_URL`을 따르지 않음). stop_reason이 end_turn이 아니면 저장하지 않는다. 키는 `ANTHROPIC_API_KEY_DOCPARSE`, 없으면 `ANTHROPIC_API_KEY`. 의존성 `anthropic` SDK.
- `parsers/azure_parse.py`: Azure Document Intelligence `prebuilt-layout`(REST `2024-11-30`, 마크다운 출력)을 표준 라이브러리로 호출한다. HTML 표(병합 칸 보존), 단어별 confidence 요약, `--high-res`·`--features`·`--pages`·`--locale`·`--model prebuilt-read`·`--json`. PDF·TIFF 쪽수와 처리 쪽수가 다르면(무료 F0의 2쪽 절단) 저장하지 않는다. 분석 요청의 시간 초과는 이중 과금을 피하려 재전송하지 않는다. 키와 엔드포인트는 `AZURE_DOCINTEL_API_KEY_DOCPARSE`·`AZURE_DOCINTEL_ENDPOINT_DOCPARSE`, 없으면 `DOCUMENTINTELLIGENCE_API_KEY`·`DOCUMENTINTELLIGENCE_ENDPOINT`.
- `check_env.py`·`.env.example`·`requirements.txt`에 두 파서를 더했다. 회귀 시험 `tests/test_anthropic_parse.py`·`tests/test_azure_parse.py`.
- 두 파서는 합성 스캔 3쪽 1건으로만 실호출 확인했고 등급·티어 배정은 없다(후보). 실문서 평가는 `docs/BACKLOG.md`.

### 추가 (1.11.0: 이미지 수치표 다중 판독 대조)
- `scripts/image_tables.py`: PDF에 이미지로 박힌 표의 격자를 쪽마다 세고 판독용 조각(표 전체·머리글·머리글 붙인 행 띠)과 `manifest.json`을 만든다. 원본 해상도 렌더 뒤 Lanczos 확대만 쓰며 값은 읽지 않는다. 쪽별 격자 수는 파서가 통째로 빠뜨린 표를 찾는 기준이다.
- `scripts/cell_vote.py`: 독립 판독 2벌 이상을 칸 단위로 대조한다. 표기 정규화(대분수·대시·쉼표 소수), 행·열 재정렬, 분류(계열을 넘는 전원 일치·과반만 확정, 그 밖은 재확인), 숫자 혼동 쌍 표시, 재확인 목록(JSON·CSV). 확정 칸만 `consensus`에 값이 있고, 어느 판독에든 있는 행·열은 합의 격자나 재확인 목록에 드러난다.
- `scripts/md_to_reading.py`: 표 조각의 파서 출력(마크다운·HTML 표)을 칸별 대조용 판독 JSON으로 바꾼다. 같은 격자의 파일이 여러 개면 실패하므로 `--suffix`로 한 파서만 고른다.
- `references/image-tables.md`와 tier-rules 「이미지로 박힌 수치표」 절: 조각 만들기 → 계열이 다른 판독 4벌 이상 → 칸별 대조 → 갈린 칸만 재확인. 서브에이전트 판독 지시문 틀, 금지 사항, 실측 수치.
- `assess_document.py`: 표본 쪽의 이미지 덮임과 유효 DPI를 재서 `signals.image_pages`·`low_dpi_image_pages`·`image_dpi_median`을 내고, 글자층이 있어도 표본의 30% 이상이 이미지 쪽이면 표·본문이 이미지인 문서로, 그 아래면 일부 쪽의 큰 이미지로 `rule_hints`에 알린다(저해상도면 원본 요청 안내).
- `llamaparse_parse.py`: `--pages`(일부 쪽만. 출력은 `_llamaparse_p4_25-27.md`로 따로 써서 전체 문서 출력을 덮어쓰지 않는다), `--items`(항목 좌표·쪽별 신뢰도를 `_llamaparse_items.json`으로 저장하고 낮은 쪽 출력), `--confidence-high`(정밀 신뢰도 채점).
- `gemini_parse.py`: `--model`, `--media-resolution low|medium|high|ultra_high`.
- 모든 파서와 `assess_document.py`가 `--help`·`-h`에 사용법을 내고 종료 코드 0으로 끝난다. 회귀 시험 `tests/test_cli_bootstrap.py`.

### 변경
- `pdfplumber_parse.py`(Tier 0): 병합 칸이 있는 괘선 표를 `rowspan`·`colspan` HTML 표로 내고, 쪽 여백의 장식 무늬 때문에 격자가 깨지면 2차원 무늬를 이루는 작은 채움 도형(선 없이 채움만, 가로·세로 3~15pt, 좌우와 위아래에 같은 크기의 이웃이 있는 것)만 빼고 한 번 더 시도한다. 한 방향으로만 이어진 도형은 점선 칸막이일 수 있어 빼지 않고, 뺀 무늬가 주로 표 안에 있거나 뺀 도형이 한 칸 안의 낱말 사이에 놓였으면 그 재시도는 쓰지 않는다. 90° 회전 쪽은 회전을 푼 사본으로 교차 대조한다. 낱말 상자가 행 경계선에 닿아 두 엔진의 위아래 칸 배정만 갈린 자리는 실패가 아니라 출력 맨 위 주석으로 알린다. 낱말을 끊는 자리만 다른 칸은 같은 내용으로 본다(글자 순서가 바뀐 값은 불일치).
- LlamaParse `agentic_plus` 크레딧 표기를 쪽당 45에서 25로 바로잡았다.
- 파서·스크립트 전부가 진입부에서 stdout·stderr를 utf-8로 고정한다(Windows cp949 콘솔).

### 수정
- `gemini_parse.py`·`generate_alt_text.py`: 폐지된 별칭 `gemini-flash-latest`(404)를 기본값에서 걷어내고 `gemini-4-hydrogen`으로 고정했다.

## 2026-11-15

### 추가 (1.10.0: HWPX 밑줄·빈칸 보존)
- `hwpx_local_parse.py` 밑줄 보존: hwpx-tomd 0.5.0의 `convert(underline=True)`를 연결했다. 밑줄 구간은 `<u>…</u>`, 공백뿐인 밑줄 run(기입용 빈칸)은 공백 수만큼 `\_`로 남아 시험지 영작 빈칸·어법 문항 밑줄 범위가 HWPX에서 복원된다. 엔진이 밑줄 빈칸을 하나라도 내면 자동으로 켜고(원문에 원래 있는 `\_` 글자는 기본 출력의 개수를 빼서 세지 않는다), 장식 밑줄만 있는 문서는 출력이 종전과 같다. `--underline`은 빈칸이 없어도 켠다. 엔진 밑줄 보존 가드·header.xml 읽기 실패 경고는 출력을 유지한 채 `경고:`로 보인다. 설치된 엔진이 옵션을 모르면 밑줄 없이 변환하고 업그레이드를 안내한다.
- `assess_document.py`: HWPX의 밑줄 run 수·공백뿐인 밑줄 run 수(`signals.underline_runs`·`underline_blanks`, 빈칸 근사)를 세고, 빈칸 후보가 있으면 자동 켜기를, 장식 밑줄만이면 `--underline`을 `rule_hints`로 안내한다.
- `hwpx_enrich.py`: 입력 md에 밑줄 표기가 있으면 정확 일치 보강에서 그 줄이 빠진다고 경고한다.
- 회귀 시험: 합성 HWPX(밑줄 run·밑줄 빈칸)로 빈칸 자동 켜기, 장식 밑줄만 있는 문서의 출력 불변, 수동 플래그, 구버전 엔진 폴백, 가드 경고 시 출력 유지, 탭 빈칸 진단, 진단 신호·힌트를 확인한다.

### 변경
- 변환 엔진 하한을 `hwpx-tomd>=0.5.0`으로 올렸다.
- `references/tier-rules.md` 시험지 절: "밑줄·빈칸은 렌더 판독만이 복원 경로"를 PDF 한정으로 좁히고 HWPX는 hwpx_local이 복원한다(밑줄 빈칸이 있으면 자동, 빈칸 없는 밑줄 구간은 `--underline`)고 고쳤다.

### 추가 (1.9.0: ODT 대조 게이트 스크립트화)
- `scripts/odt_verify.py`: SKILL.md ODT 규칙(원본 `content.xml` 문단 전수 대조)을 코드로 옮겼다. 문단 누락·읽기 순서·중복·표 행의 셀 대응(머리행 표시)·`meta.xml` 제목·책갈피 안내문 혼입을 검사해 PASS 0·FAIL 1을 낸다. 안내문은 본문에 실제로 나오는 횟수까지는 정상으로 본다. 원본과 출력은 같은 정규화(강조·이스케이프·링크·각주 표식·HTML 태그)를 거친다. 띄어쓰기만 다른 문단·표 행, 머리말·꼬리말, 내장 이미지 미추출(ODT 안 경로만 가리키는 참조 포함)은 판정과 별개로 보고하고, 각주 본문은 존재만 본다.
- `scripts/make_odt_fixtures.py`: 실명·실제 기관 없는 합성 ODT 5종(머리행·병합 셀 표, 공문 상하단·글상자·머리말·꼬리말, 이미지·각주, 제목·책갈피 안내문, 본문에도 있는 안내문·밑줄 빈칸)과 기준 마크다운을 표준 라이브러리만으로 결정론적으로 만든다.
- `assess_document.py`: ODT 내장 이미지 수(`signals.embedded_images`)와 "이미지 내용은 따로 판독" 힌트.
- 회귀 시험 `tests/test_odt_verify.py`: 기준 출력 통과, 글상자 누락·머리행 소실(Mistral 양상)·행 평탄화·순서 뒤바뀜·중복·안내문 혼입 검출, 꼬리말 출력·밑줄 빈칸·연락처 링크·각주·표 셀 띄어쓰기의 오탐 방지, Pandoc 단독 변환의 글상자 누락 재현(pandoc 있을 때).

## 2026-10-28

### 변경 (1.8.1)
- 변환 엔진 하한을 `hwpx-tomd>=0.4.1`로 올렸다. 새로 설치하면 PyPI 0.4.1이 깔려 구역이 10개 이상인 문서의 구역 순서 오류가 고쳐진 엔진을 쓴다.

## 2026-10-25

### 수정 (1.8.0)
- 표 교차 대조에서 지원되는 PyMuPDF API에 `use_layout=False`를 명시해 layout 모델 설치 여부에 따른 괘선표 누락을 막는다. 인수가 없는 구형 API는 기존 호출을 유지한다.
- 표 탐지 알고리즘의 pdfplumber 공통 계보를 설명에 반영하고, 구형·현재 API·내부 오류 전파·실제 PDF 셀 배치 회귀시험을 추가한다.

### 변경 (1.7.0)
- LlamaParse·Mistral OCR의 `--help`·`-h`는 API 키·선택 SDK 없이 종료 코드 0으로 도움말을 표시한다. 잘못된 옵션·누락된 옵션 값·Mistral OCR의 초과 파일 인자는 종료 코드 2로 거부한다.
- 입력 파일·지시 파일을 API 요청 전에 검사한다. LlamaParse의 명시된 다중 입력 중 잘못된 파일이 있으면 크레딧 조회·파싱 모두 시작하지 않는다. 파싱 티어·언어·지시·크레딧 조회, 자동 파일 선택과 기존 OCR 요청 옵션은 유지한다.
- SDK 없는 subprocess 회귀 시험으로 종료 코드, 무호출 오류 처리, UTF-8 출력·파일명·옵션·자동 선택을 확인한다. 외부 네트워크는 차단하며 서비스 성공·파싱 품질 검증과 구분한다.

### 수정
- `opendataloader_parse.py`: 쪽 주석만 남은 스캔 결과를 성공으로 저장하던 오류를 수정. 본문 유무 검사에서 생성된 쪽 주석을 제외하고 빈 결과는 출력 없이 종료 코드 1을 반환한다. 정상 Markdown과 쪽 주석은 그대로 저장한다.
- ODL 회귀 시험 추가: 빈 결과·쪽 주석·빈 표 거부, 이전 출력 제거, 한국어·표·숫자 본문과 쪽 주석 보존.

## 2026-10-16

### 변경
- `parsers/gemini_parse.py`: 기본 thinking 억제를 `thinking_budget=0`에서 `thinking_level="low"`로 전환. Google이 후속 모델부터 `thinking_budget`을 400으로 거부한다고 공지했고, 현재 `gemini-flash-latest`(=gemini-3.8-flash)는 `minimal`을 거부해 `low`가 가장 낮은 단계다. 1쪽 PDF 실호출로 기본·`--thinking` 모두 확인.

## 2026-10-06 (1.6.0: ODT 지원 + 시험지 규칙 보강)

### 추가
- **ODT 티어**: `assess_document.py`가 `.odt`를 진단하고(티어 `odt`, 추천 `openai`), `openai_parse.py`가 ODT MIME을 등록한다. 진단 힌트로 Pandoc 단독 변환의 조용한 누락(content.xml 전수 대조 필수)과 `dc:title` 안내문 혼입 검사를 낸다. tier-rules 비PDF 표·호환성 매트릭스에 ODT 행. Mistral은 ODT를 받지만 표 머리행을 빠뜨려 본문 교차 2순위로만 추천(`mistral_parse.py` MIME 등록). LlamaParse·Upstage의 ODT 수용은 미확인.
- **시험지 절**: 밑줄·빈칸이 hwpx_local·ODL·PyMuPDF 전부에서 소실돼 교차검증으로 잡히지 않으므로 대조 통과 후에도 전 쪽 렌더 판독을 건너뛰지 않는다(HWPX 쪽 근본 원인은 `Engccer/hwpx-tomd#3`). 지문 머리 만화·삽화가 문항 근거인 경우의 시각 판독 규칙, 키 없는 환경의 대안 3자 조합.

## 2026-09-27 (1.5.0: 정합성 감사 반영 + 결함 수정)

### 변경
- **스캔본 티어 규칙을 진단 스크립트에 맞춤**: 스캔본은 진단이 쪽수 티어를 한 단계 올린다. 15쪽 이하 스캔 → LlamaParse v2 + Upstage, 16쪽 이상 → v2 + Upstage + Mistral. tier-rules의 「스캔 small = Gemini 단독」은 진단 경로로 도달할 수 없어 없앴다.
- HWPX·HWP 상세(결정론 보강·하이브리드·Upstage 교차 조건·엔진 결함 처리·세부 절차)를 조건부 문서 `references/hwpx.md`로 모았다. SKILL.md에는 포인터 한 줄.
- 손글씨 캐스케이드 repair 모델을 「Opus 기본, 비용 절감 시 Sonnet」으로 통일(옛 「Sonnet 권장·Opus 동급」 잔존 제거). Gemini 서술은 세대 중립(`latest` 별칭)으로, 정본은 SKILL.md small 티어 주의.
- Step 3: macOS에는 `timeout`이 없음을 본문에 적고 대체(gtimeout 또는 빼고 수동 종료)를 둔다. `--lang`을 llamaparse·gvision에도 넘긴다.
- Step 5: 로컬 결정론 파서 PASS 채택은 Step 5·6을 생략하고 Step 7 최종 점검은 한다(종전 「Step 5~7 생략 가능」의 범위를 명확히), 스캔 수기 양식 표 숫자는 Gemini·LlamaParse v2를 투표에서 빼고 Upstage·Mistral만. 규칙 우선순위 요약에 포맷 게이트를 넣고, 정확성 critical 3자 규칙은 포맷 게이트 PASS면 해당 없음.
- tier-rules·postprocess·hwpx에 목차. v2 이전 「Upstage Primary」 잔존 문장, 옛 Gemini 커버리지 조건, 정정 흔적을 고침. postprocess Step 7의 이미지 무조건 제거를 「장식만 제거, 본문 다이어그램 보존」으로, fusion-prompt 출력 형식이 `<br>`·`<mark>`·쪽 주석을 허용하도록.
- 날짜·실측 경위는 같은 규칙 절의 근거 줄·gotchas로 옮겼다.

### 수정
- `generate_alt_text.py`: `--map`·`--output` 부모 폴더를 만든다(Step 4 명령의 `_work-docparse/`가 없어 유료 호출 뒤 매핑·출력을 모두 잃었다).
- `apply_corrections.py`: 원본 쪽 `pdf15`·`pdf123`의 뒷자리가 인쇄 쪽(5·23)으로 새 엉뚱한 쪽을 조용히 치환하던 파싱 수정. 라벨 쪽 주석(`p.pdfN`·`p.Ⅰ-5`)은 경계가 아니라 그 본문이 앞 숫자 쪽 구간에 속한다는 동작을 설명문에 명시.
- `assess_document.py`: ≤20p 시각 렌더링 힌트를 쪽수로 건다(16~20쪽·15쪽 이하 스캔본에서 빠졌다).
- `gvision_parse.py`: 모든 쪽이 빈 결과면 출력 없이 1(실행 계약).
- `requirements.txt`: `hwpx-tomd>=0.2.2`.
- 시험 11건 추가(`tests/`, 네트워크 없음. 기존 3건과 합쳐 14건).

## 2026-09-23

### 추가
- `hwpx_enrich.py`: 쪽 번호 2차 정렬(1차 LIS가 건너뛴 쪽만 빈 쪽 채우기), 제목 3쪽 규칙, pdf 라벨 접두 제외. `tests/test_hwpx_enrich.py`(assign_pages 회귀 3건) 신설.

## 2026-09-11

### 추가
- `hwpx_enrich.py --page-comment-every`: 쪽 주석을 제목 앞뿐 아니라 쪽이 바뀐 첫 본문 줄(표 첫 줄 포함) 앞에도 낸다. `--italic`: 기울임 run은 `*…*`, 문단 전체 기울임인 표 밖 줄은 `> *…*`.

### 변경
- `apply_corrections.py`: 쪽 한정 치환은 구간이 다음 주석 쪽 직전까지를 덮는 것으로 보고, 정확 범위를 먼저 시도한 뒤 경계 포함은 폴백으로.

## 2026-09-03 (openai 인자 오해석 차단)

### 수정
- `openai_parse.py`: 파일을 둘 이상 주면 마지막 것만 조용히 파싱하던 것, 값 자리에 플래그가 오면 삼키던 것을 모두 거부한다.

## 2026-09-03 (파서 13종: OpenAI 편입)

OpenAI 모델을 부르는 `openai_parse.py`를 후보 파서로 추가. **등급·티어 배정은 없다** — 실측 0건이라 `parser-eval` 평가 전까지는 후보로만 존재한다.

### 먼저 확인한 것: OpenAI에는 전용 파서·OCR 모델이 없다

공식 문서 기준으로 Upstage Document Parse·Mistral OCR·Cohere Parse에 대응하는 **단일 목적 파싱 엔드포인트가 존재하지 않는다**. 문서 파싱의 공식 경로는 Responses API(`/v1/responses`)에 PDF·이미지를 넣고 범용 멀티모달 모델이 마크다운을 쓰게 하는 것이다(쿡북 "Vision and Document Understanding"). 따라서 이 파서는 **전용 파서 계열이 아니라 Gemini 계열**로 분류한다.

### 추가

- `parsers/openai_parse.py` → `_openai.md`. `OPENAI_API_KEY` 필요. SDK 없이 urllib로 REST를 직접 호출하므로 새 pip 의존성 없음(PDF 분할에 기존 PyMuPDF 사용).
- 기본 모델 `gpt-5.6-terra`(컨텍스트 1,050,000·최대 출력 128,000·text+image 입력·`reasoning.effort` none~max). `--model gpt-5.6-luna`(저비용 대량)·`gpt-5.6-sol`(최난도)로 교체 가능.
- 전사 품질 옵션: `--effort`(기본 medium)·`--verbosity`(기본 high, 문자 그대로에 가깝게 쓰게 하는 공식 쿡북 권고)·`--detail`(PDF는 auto|low|high, 이미지는 original 추가).

### 장문 요약화에 대한 설계 (Gemini에서 배운 것을 기본값으로)

범용 LLM은 긴 입력에서 전사 대신 요약으로 빠져 본문을 조용히 버린다(187p 실측으로 Gemini에 "장문 Primary 금지"가 붙은 이유). 같은 결함을 그대로 들이지 않으려고 **PDF를 기본 8쪽 구간으로 나눠 호출**하고(`--pages-per-call`, PyMuPDF로 구간 PDF 생성) 출력에 `<!-- p.9-16/20 -->` 구간 주석을 남긴다. `--pages-per-call 0`이면 파일 전체를 1회 호출한다(PyMuPDF 불필요, 장문 비권장). ⚠ **분할은 완화일 뿐 제거가 아니다** — 구간별 분량을 원문 쪽수와 대조하는 것이 이 파서를 장문에 쓰기 위한 전제다.

### 구조적 제약

- 입력은 PDF·이미지·Office(`.docx`·`.pptx`·`.xlsx`). Office는 API가 **텍스트만 추출하고 쪽 이미지·도표를 보지 않는** 경로라 품질은 로컬 결정론 파서(`docx_local`·`xlsx_local`)가 난다. 다만 **그것은 등급이지 입력 경계가 아니므로** 받을 수 있는 형식은 받아 둔다(로컬 파서가 텍스트박스·각주로 거부·승격할 때 이 파서가 후보로 남는다). 실행 시 텍스트 전용 경로임을 경고로 알린다. HWPX는 API가 형식 자체를 모른다.
- 요청당 파일 50MB 상한. 구간·단일 파일 어느 경로든 32MB를 넘으면 호출 전에 멈춘다.
- PDF는 API가 텍스트 레이어와 쪽 이미지를 함께 넣어 준다(`detail` 기본 auto = GPT-5.6에서 high).

### 실행 계약 (2026-08-31 계약 준수)

- 429·5xx는 지수 백오프 2회 재시도(총 3회). 구간이 하나라도 실패하거나, 응답 `status`가 `completed`가 아니거나(출력 상한 도달 등 절단), 모델이 거부하거나, 전 구간이 비면 **출력 미작성 + 종료 코드 1**. 실행 시작 시 이전 출력 제거. 비-TTY 안전.

### 검증

- 오프라인 회귀 **70종 통과**(인자·응답 파싱·펜스 제거 안전성·PDF 분할·재시도·실패 계약·stale 제거·Office 경로·크기 가드). 네트워크는 스턴.
- **실호출 3건 통과**(합성 1쪽 PDF·DOCX·XLSX, `--effort low`). 문서에 적힌 요청 스키마(`input_file` base64 + `detail` + `reasoning.effort` + `text.verbosity` + `max_output_tokens`)가 실물과 일치했고, 제목·표·숫자가 정확히 나왔다.
- ⚠ **실측 발견**: XLSX는 API가 스프레드시트를 재가공해 넣어 **원본에 없는 `index` 열이 붙어 나온다**(시트당 앞 1,000행 제한과 같은 결의 문제). `gotchas.md`에 기록.
- ⚠ 이것은 스모크 테스트이지 평가가 아니다. 합성 1쪽으로는 완전성·장문 거동·스캔 판독을 말할 수 없으므로 등급은 「미평가」로 남는다.

### 같이 고친 것

- `.gitignore`에 `*_cohere.md`가 빠져 있었다(2026-09-03 Cohere 편입 시 누락). `*_openai.md`와 함께 추가.

## 2026-09-03 (파서 12종: Cohere Parse 편입)

2026-08-27 출시한 Cohere Parse(`parse-v5.0`)를 후보 파서로 추가. **등급·티어 배정은 없다** — 실측 0건이라 `parser-eval` 평가 전까지는 후보로만 존재한다.

### 추가
- `parsers/cohere_parse.py` → `_cohere.md`. `COHERE_API_KEY` 필요(트라이얼 키 월 1,000콜 무료, 이후 $1.50/1,000쪽). SDK 없이 urllib로 `/v2/parse` REST 직접 호출 — 새 pip 의존성 없음.
- 마크다운 + HTML 표 + 이미지 설명(`<!-- 이미지 id (category): 설명 -->` 주석). 한국어가 9개 안정 지원 언어에 포함.

### 편입 판단 근거
- **넣은 이유**: 한국어 안정 지원 + 쪽당 단가가 우리 클라우드 파서 대역에서 가장 낮은 축(장당 약 2원, corepin과 동급) + 공급사 벤치마크상 Mistral OCR 4보다 위. Mistral과 같은 슬롯(대용량 완전성·교차검증)의 경쟁자다.
- **넣되 등급을 비운 이유**: 공급사 벤치마크는 근거가 아니다. `parser-eval` 능력 매트릭스에는 형식 가능 여부만 채웠고(텍스트 PDF·스캔 PDF·이미지 가능, HWPX·DOCX·XLSX 불가), 등급은 첫 평가에서 매긴다.

### 구조적 제약 (다른 클라우드 파서와 다른 점)
- 엔드포인트가 **이미지만** 받는다 → PDF는 PyMuPDF로 렌더해 **쪽당 1회 호출**. 쪽수 = 호출 수 = 과금 단위(gvision과 같은 경유 구조).
- 쪽당 출력 상한 8,192 토큰. API가 절단 신호를 주지 않아 출력 토큰 8,000 이상인 쪽을 경고로 표시한다.
- confidence 미제공(gvision과 달리 저신뢰 판독 표적을 만들지 못함).
- 입력 상한(20MB·50MP) 초과 시 렌더 배율을 자동으로 낮춘다.

### 실행 계약 (2026-08-31 계약 준수)
- 쪽 호출 429·5xx는 지수 백오프 2회 재시도(총 3회), 그래도 실패한 쪽이 하나라도 있으면 출력 미작성 + 종료 코드 1. 전 쪽 공백도 동일. 실행 시작 시 이전 출력 제거. 비-TTY 안전.

### 검증
- 오프라인 회귀 29종 + 재시도 분기 3종(429 재시도 후 성공·401 즉시 실패·500 3회 후 오류) 통과.
- **실호출 1회 스모크 테스트 통과**(한국어 합성 1쪽: 제목·소제목·괘선 표 3행·목록·숫자). 문서에 적힌 응답 스키마(`pages[].markdown.content`)가 실물과 일치했고, 한글 제목이 `#`/`##` 헤딩으로, 표가 `<table><thead>/<tbody>`로, 숫자 2·4·13이 정확히 나왔다. 가운뎃점(`·`)도 보존.
- ⚠️ **이것은 스모크 테스트이지 평가가 아니다.** 합성 1쪽으로는 완전성·장문 거동·스캔 판독을 말할 수 없으므로 특성 비교표의 등급은 `parser-eval` 평가 전까지 「미평가」로 남는다.

## 2026-08-31 (적대적 감사 반영: 실패를 실패로 말하게 + 진단·규칙 정합)

외부 감사(codex, 22건)를 코드로 교차 검증해 확인된 것만 반영. 합성 입력 회귀 27종 GREEN.

### 실행 계약 (파서 11종 + 스크립트 공통)
- **종료 코드**: 출력 파일을 만들었을 때만 0. 오류·빈 결과·검증 실패·부분 결과는 출력 없이 1. 종전에는 모든 CLI가 오류를 찍고도 0으로 끝났다.
- **잔존 출력 제거**: 실행 시작 시 같은 이름의 이전 출력을 지운다. 실패한 실행 뒤 어제 파일이 오늘 결과로 퓨전에 편입되는 경로 차단.
- **부분 결과 차단**: LlamaParse `(내용 없음)` 자리표시자 저장 금지, Gemini MAX_TOKENS 절단본 저장 금지, Upstage 비동기 배치 누락·다운로드 실패 시 전체 실패, Mistral 응답 쪽수 ≠ 원본 쪽수면 실패, ODL 실제 글자 0이면 실패, Google Vision 페이지 호출 실패(429·5xx 백오프 재시도 2회, 총 3회 호출 후)면 전체 실패.
- **HWPX 경고 두 계급**: recall 미달·마커 누락은 출력 미작성(다른 로컬 파서와 같은 fail-closed), 이미지 존재·제어문자 제거는 안내만.
- **pdfplumber PyMuPDF 필수**: 교차 투표 없는 PASS 폐지.

### 로컬 파서 사각지대
- docx_local: OMML 수식(`m:oMath`) 존재 시 거부(양쪽 관점 모두 못 읽어 recall로 안 잡히는 대칭 유실). 머리글·바닥글 이미지도 경고 집계.
- xlsx_local: 도형·텍스트박스 텍스트 존재 시 거부, 셀 주석·메모 개수 고지.
- upstage: header/footer/page_number로 제거한 텍스트 표본을 표준 출력에 남긴다.

### 진단·비교·후처리
- `assess_document.py`: **추천 표를 SKILL 정본과 일치**(medium=LlamaParse+Upstage, large/xlarge=LlamaParse+ODL, 스캔은 ODL 제외+Upstage(+Mistral)). 종전 medium=Upstage+Gemini, large=ODL+Upstage로 정본과 반대였고 스캔에도 ODL을 추천했다. 텍스트 레이어 표본을 앞 3쪽 → 앞 3쪽+전체 분산 12쪽 과반으로(표지 이미지 보고서 오판 해소). `signals`(PUA 밀도·라틴 비율·표본 쪽)와 `rule_hints`(진단으로 걸린 tier-rules 절) 추가. `import pymupdf` 우선(구 `fitz` 별칭이 stdout에 경고를 찍어 JSON 오염).
- `compare_outputs.py`: 표 개수·실제 글자 수를 추천에 반영, `reasons` 출력.
- `generate_alt_text.py`: 페이지 실패 1회 재시도, 미매핑 placeholder는 원문 유지(빈 문자열로 지우지 않음), 실패·미매핑 시 종료 코드 1.
- `normalize_odl.py`: 이미지 placeholder를 삭제하지 않고 `(이미지: alt)` 표식으로 축약.
- `apply_corrections.py`: 쪽 주석이 있는 마크다운에서 「원본 쪽」이 채워진 행은 그 쪽 구간에서만 치환. 전역 다중 치환은 경고.
- `check_env.py`: pdfplumber에 PyMuPDF 요구, ODL에 Java 실행 파일 점검, gvision은 requests가 아니라 PyMuPDF 점검.

### 문서 정합
- SKILL.md 보정 규칙 목록을 tier-rules 판정 절 전부(21개)로 완성하고 「적용/해당 없음」 판정·Step 8 기록을 요구. Step 3에 실행 계약·bash 기준 명시(PowerShell 대체). 외부 비공개 스크립트 참조 제거.
- tier-rules.md 「규칙 우선순위」 신설(포맷 게이트 > 금지 > 필수 추가 > 권장). 프랑스어 절 근거 `n=12` → `n=2`(장부 doc.id 기준 계수 규칙 위반이었다). 학생 답안 절의 Gemini 금지를 thinking OFF 조건부로 정정(앞 절과 모순).
- fusion-prompt.md 전면 개정: 기준선을 Upstage 고정에서 「티어가 정한 Primary」로, 「단일 파서에만 있는 내용 제외」를 「원본 확인 후 삽입/제외」로.
- README Gemini 30p → 15p(SKILL과 불일치). `.gitignore`에 `_pdfplumber`·`_xlsxlocal`·`_docxlocal`·`_with_alt` 출력 추가.

### 감사 지적 중 반영하지 않은 것
- ODL 이미지 삭제·Upstage 머리말 제거를 "의미 판단 없는 삭제"로 본 지적: 두 동작 자체는 의도된 노이즈 정책이라 유지하되, 삭제된 것이 흔적 없이 사라지지 않게(표식·표본 출력) 보완했다.
- PowerShell 명령 불일치: 실행 환경이 bash(Git Bash·macOS)라 명령을 바꾸지 않고 기준·대체법만 명시했다.

## 2026-08-30 (규칙마다 근거 강도 병기 + 비PDF 표 내부 모순 정정)

- **장부 소급 3건 연결**: 규칙만 있고 장부 판정이 없던 세 절(ODL 본문 숫자 검증 게이트, 인쇄체 인구통계 교차표, 인쇄용 책자 연속 표·병합셀)을 `parser-eval` 장부에 소급 기입(`20260514-odl-numeric-dropout`·`20260705-demographic-crosstab`·`20260828-print-booklet-merged-cells`, 9행)하고 각 절의 `*근거:*` 줄에 eval_id·doc.id·등급을 병기. 연속 표 절의 `n≈3`은 장부에 문서 1건만 있어 `n=1`로 정정.

- **`references/tier-rules.md`의 모든 판정 절에 `*근거:*` 줄 추가**(25개 절). 규칙이 문서 몇 건에서 나왔는지(`n=12`·`n=1`·`미표기`·`능력표`)를 규칙 옆에 적는다. 종전에는 12건에서 나온 규칙과 1건에서 나온 규칙이 같은 문장 형식이라, 결과가 어긋났을 때 규칙과 문서 중 무엇을 먼저 의심할지 알 수 없었다. 파일 첫머리에 읽는 법 표를 두고, 하위 절은 상위 절 근거를 승계한다.
- 분포 실측(표기 25개 = 판정 규칙 21 + 비판정 4): **`n=1` 9**, `n=2` 2, `n=3` 2(`n≈3` 포함), `n=12` 1(프랑스어), `미표기` 3, 상위 절 승계 2, 산출물 2종 대조 1, 단계별 1(HWP/HWPX: 1~2단계 n=33 / 4~5단계 n=1) / 능력표 2·정책 1·방법 규칙 1. **판정 규칙 21개 중 9개가 단일 문서**에서 나왔다. 규칙이 틀렸다는 뜻이 아니라 일반화 범위가 그 문서 하나라는 뜻이며, `parser-eval` Mode A의 우선순위가 여기서 나온다.
- **근거 세는 단위를 규칙으로 못 박았다**: 매수·학급·표본은 문서 수가 아니다(답안 80매도 문서로는 2건), 같은 문서를 여러 번 평가한 것도 문서 수를 늘리지 않는다, 장부가 두 산출물을 한 `doc.id`로 기록하면 그것이 기준이다. 첫 표기에서 손글씨 절을 `n≥5`(최강 등급)로, 합본 절을 `n=1`로 매긴 것이 정확히 이 단위 혼동이었다. 즉 **판정 규칙 21개 중 10개(약 절반)가 단일 문서에서 나왔다.** 규칙이 틀렸다는 뜻이 아니라 일반화 범위가 그 문서 하나라는 뜻이며, `parser-eval` Mode A의 우선순위가 여기서 나온다.
- **비PDF 포맷 표의 내부 모순 정정**: 같은 파일의 「XLSX·DOCX 로컬 결정론 파서」 절과 SKILL.md 티어 표는 DOCX·XLSX에 로컬 파서를 1순위로 두는데, 아래 「비PDF 문서 포맷별 파서 선택」 표만 여전히 `Upstage + LlamaParse v2`였다(2026-08-11 로컬 티어 신설 때 함께 갱신되지 않은 잔재). 두 표를 로컬 파서 우선으로 맞추고, 호환성 매트릭스의 `hwpx_local` 열을 `로컬 결정론 파서` 열로 넓혀 pdfplumber·docx_local·xlsx_local을 함께 담았다.
- 매트릭스에 `O`의 뜻을 명시: **입력으로 받을 수 있다는 뜻이지 잘한다는 뜻이 아니다.** 형식 불가와 성적 미달을 한 표에 섞으면 초기 선점 파서 외에는 재평가 기회가 오지 않는다(`parser-eval/references/capability.md`).
- **스캔 티어 절의 대역 오기재 정정**: 「텍스트 레이어 없음」 절이 80p 스캔 의무기록 A등급 실측을 **medium(16~60p) 항목에** 인용해 왔는데, 같은 절의 정의상 **80p는 large(61~100p)**다. 실측이 있는 쪽은 large이고 medium은 파생 배정인데 정확히 반대로 적혀 있었다(근거 마커를 달면서 이 오류를 검증 없이 승계할 뻔한 것을 별도 컨텍스트 리뷰가 잡았다). 인용을 large 항목으로 옮기고 medium은 "이 대역 자체의 실측은 없다"로 명시.
- 읽는 법 표에 없던 `n≈N`(건수가 기록으로 확정되지 않음)을 정의하고, 정의 없이 쓰던 `n=N subset` 표기는 **폐기**했다(상위 절 승계로 적는다 — 부분집합에 새 번호를 매기면 독립 근거로 오독된다).
- **`n=33` 과대 표기 정정**: HWP/HWPX 절차 절은 7단계인데 33종 근거는 **1~2단계(hwpx-tomd 변환 정확도)에만** 해당한다. 4~5단계(`hwpx_enrich` 보강·kordoc 대조)는 2026-08-28 단일 554쪽 보고서(n=1)이고 6단계는 변환 실패 대응이라 문서 수 개념이 없다. 절 전체가 파일에서 가장 두꺼운 근거를 두른 꼴이었다. 단계별로 쪼개 적고, 「여러 단계를 담은 절은 가장 두꺼운 근거를 절 전체에 적지 않는다」를 읽는 법에 규칙으로 넣었다.

## 2026-08-29 (수식 판정 방법 정정: 소실이 아니라 PUA 잔존)

- `references/tier-rules.md` 수식 시험지 절의 **기전 서술이 틀렸던 것을 정정**. "ODL·Upstage가 수식 글리프를 통째로 버린다 / 텍스트 레이어 추출이 빈 문자열을 반환한다"는 사실이 아니다. 실제로는 **HancomEQN 글자가 유니코드 사용자 정의 영역(PUA, U+E000~F8FF) 코드로 그대로 잔존**하고 렌더만 되지 않는다. 사람이 못 읽는 결과는 같지만 **탐지 방법이 달라진다**.
- 그래서 **"조사만 남고 피수식어가 빈 칸"이라는 판정 방법을 폐기**하고 **PUA 코드포인트 계수**로 교체. 자리는 비어 있지 않고 PUA 바이트가 차지하고 있다(같은 문서 조사 앞 공백 폭 실측 {0칸 11, 1칸 454, 2칸 이상 0}).
- 실측 재확인(서울대 78쪽 기출): PUA 덩어리 LlamaParse 0 / Upstage 731 / ODL 646(코드포인트 0 / 1,227 / 1,275), LaTeX 토큰 450 / 0 / 0.
- **판정은 절대 개수가 아니라 밀도로 한다.** 수식 없는 한컴 PDF에서도 ODL이 원문자·기호를 PUA로 흘려 14·102·225 덩어리가 나온다(대조 파서 출력 38종 전수 확인). 본문 1만 자당 PUA로 재면 수식 없는 문서 6.3~8.2 대 수식 시험지 114.1~211.6으로 14~34배 벌어진다. 임계는 1만 자당 100.
- 해설 표 라벨 회수 수치도 실측으로 교체: `활용 모집단위` Upstage·ODL 15/15, LlamaParse 9/15(절 제목이 첫 열 라벨 셀에 병합). 이미지 축 한 줄 추가(Upstage figure-description의 사실 오류, ODL 이미지 참조 0).

## 2026-08-29 (평가 도구 parser-eval 이관)

- **`scripts/score_transcription.py`·`scripts/diff_fidelity.py`를 `parser-eval` 스킬로 이관.** 두 스크립트는 파싱 도구가 아니라 **파서를 견주는 도구**다. 파서 비교평가가 다섯 건 쌓이는 동안 그중 두 건이 HWPX 엔진 비교(hwpx-tomd vs python-hwpx)였는데, 그건 docparse가 아니라 `hwpx-automation`·`hwpx-tomd` 영역이라 평가 절차를 docparse 안에 두면 소속이 어긋난다. 평가 워크플로우는 docparse·hwpx-automation·check-stack-updates 세 스킬을 가로지르므로 독립 스킬(`parser-eval`)로 분리했다.
- `SKILL.md` 스크립트 표에서 두 항목 제거 + 이관 안내 한 줄. `references/tier-rules.md`의 `diff_fidelity.py` 호출 경로, `references/handwriting-cascade.md`의 CER/WER 채점 도구 위치를 새 경로로 갱신.
- 파싱 방법·프롬프트(캐스케이드 절차, 티어 규칙)는 그대로 docparse가 정본이다. 옮긴 것은 **견주고 채점하는 절차**뿐이다.

## 2026-08-29 (수식 시험지·pdftotext 함정)

- `references/tier-rules.md`: **수식이 있는 시험지는 LlamaParse v2가 유일한 Primary**. ODL·Upstage는 HancomEQN 계열 수식 글꼴의 변수·수치를 통째로 버린다(서울대 78쪽 면접·구술고사 기출 실측). 판정 방법과 역할 분담(수식은 v2, 해설 표 행 구조는 Upstage 기준으로 대조) 명시.
- `references/tier-rules.md`: **`has_text_layer: true` 인데 pdftotext만 한글을 못 뽑는 경우**. 한컴 PDF에서 poppler가 한글을 공백으로 떨구지만 ODL·LlamaParse·Upstage는 정상 추출한다. pdftotext 결과가 비었다고 스캔 티어로 승격하지 말 것.

## 2026-08-28 (하이브리드 경로)

- `hwpx_enrich.py`: `--title-table`(제목 역할 2칸 표 승격), `--heading-regex` 상대 수준 `+N`(같은 규칙 형제 동수준·H1 비부모), 정규식이 스타일 승격보다 우선·목차 잔재(끝이 ' 숫자') 제외, 레이아웃 표 판정 `<br>` 분할, 구역 머리말 재출력 중복 H1 제거, 바닥글 앞·뒤 자리 쪽 번호 인식.
- SKILL.md: 초안 HWP + 인쇄 PDF 하이브리드 절차(구조는 HWP·내용은 PDF, 간지 표 H1, 그림→텍스트 재조판 함정, PUA 글리프) 추가.

## [3.22] - 2026-08-28

### 추가
- **`scripts/hwpx_enrich.py`**: hwpx-tomd 출력에 HWPX 메타를 결정론적으로 입히는 보강기. 개요 스타일→`#` 제목, `charPr` 취소선→`~~`·글자색→`<mark>`, 인쇄 PDF 쪽 번호→`<!-- p.N (pdf M) -->`(pdftotext 쪽 텍스트와 전역 LIS 정렬, 앞으로만 넓히는 탐색은 반복 조사지에서 튀어 폐기), 간지 레이아웃 표·머리말 잔재 삭제. 문단 단위 정확 일치로만 치환하고 미매칭은 보고서에 남긴다. 실측: 554쪽 교육부 정책연구 최종보고서 HWP에서 제목 301·서식 런 729·쪽 주석 134, 원본 오탈자 임의 교정 0건.
- **`scripts/apply_corrections.py`**: 정본 수정 목록 CSV 적용기(오탈자·개인정보·표기 정규화·원본 결함 기록). 원문 0회면 오류 종료, 치환 후 잔존 검사, 원본 쪽 자동 채움.
- SKILL.md **Step 0.5 편집 원본 탐색** 신설: PDF 파싱 전에 HWP·HWPX·DOCX 편집 원본을 먼저 찾는다(원본이 옆 폴더에 있었는데 PDF를 LLM으로 파싱한 사고의 교훈).
- tier-rules **「인쇄용 책자 PDF의 여러 쪽에 걸친 표·병합셀」** 절 신설(연속 표 잇기·병합값 반복 기입·1:1 대응 금지·셀 위치 대조 필수). fusion-prompt의 「병합셀 평탄화, 손실 허용」을 「병합값 반복 기입, 1:1 대응 생성 금지」로 교체. postprocess에 `<page_header>`·`<u>`·`< 표`·가운뎃점 공백 패턴 추가. Step 7에 원본 오탈자 임의 교정 금지 명시.
- HWP 티어 갱신: kordoc은 rowSpan/colSpan 명세·장 제목 보조 메타로 재평가(쪽 번호는 추정이라 불채택), pyhwp·한컴 COM의 strikeout은 오판 확인(표지 제목까지 취소선)으로 불채택, hwp2hwpx 예외 유형별 폴백 기록.

### 엔진(hwpx-tomd 0.2.2, 이 작업에서 발견·수정)
- 다중 run 문단의 run 경계 공백 삽입(「내용 은 파란색 으로」), 셀 안 중첩표 평탄화 시 단어 접합(「학습지도생활지도와」), 표·그림 `<hp:caption>` 272건 누락(단어 recall이 목차 중복 문구 때문에 못 잡던 손실). 세 건 모두 합성 HWPX 회귀 테스트와 함께 엔진 저장소에 반영.

## [3.21] - 2026-08-11

### 추가
- **Office 로컬 결정론 파서 2종 신설**: `parsers/xlsx_local_parse.py`(openpyxl)·`parsers/docx_local_parse.py`(python-docx). XLSX·DOCX는 셀 값·병합 범위·헤딩 스타일이 XML에 명시된 포맷이라 Tier 0 철학(원본이 명시적이면 LLM 추론은 하방 위험)을 그대로 확장한다. `assess_document.py`가 두 포맷에서 로컬 파서를 추천 선두에 배치(구: Upstage·LlamaParse만).
  - xlsx_local: 병합은 범위 명시 기록(거부 아님), 숨김 행·열 데이터 보존·고지, 미계산 수식은 원문 보존. 검증 게이트는 openpyxl 추출값 전체 vs 원시 XML 자체 해석(zipfile+ElementTree 독립 파스)의 시트 단위 값 멀티셋 대조 — 불일치 시 출력 미작성.
  - docx_local: 본문 블록(헤딩·단락·표) 문서 순서 보존, document.xml 전수 recall 토큰 대조("가장 가까운 조상 w:p" 집계로 run 분절 안전). 텍스트박스·필드 텍스트는 누락으로 반드시 드러나 거부, 각주·미주 텍스트·중첩 표도 거부(조용한 유실 차단).
  - 실측(2026-08-11): 실제 법률안 DOCX 토큰 1,063건 완전 일치 PASS, 병합 263범위 동아리 명부 XLSX PASS(수식 캐시·숨김 열 고지 포함), 각주 있는 3,611토큰 보고서 정직 거부, 서드파티 텍스트박스 픽스처 누락 토큰 명시 거부. 합성 파일 테스트 21종 GREEN.
  - 구현 함정 기록: python-docx 병합 감지에서 lxml 프록시 `id()`만 저장하면 GC 후 id 재사용으로 정상 셀을 병합 오인(실측 재현) — 참조 보관으로 해결(tier-rules 기록).
- **`pdfplumber_parse.py --strategy text` (opt-in)**: 괘선 없는 정렬 표를 pdfplumber·PyMuPDF 양쪽 text 전략 교차 투표 + 단어↔셀 대조로 지원. 산문 오인은 추정 열 경계가 단어를 관통해 쪼개므로 단어↔셀 대조가 거부함을 실측(두 엔진이 같은 43x14 쓰레기 표에 수렴했으나 거부). 렌더링 시 데이터 없는 빈 간격 행 제거(lines 전략의 빈 행은 양식 정보라 보존). PASS 의미의 경계(열 구획 정보 부재)와 text 전략 교차 투표의 독립성 한계를 tier-rules에 명시.
- `requirements.txt`·`scripts/check_env.py`에 openpyxl·python-docx(>=1.1.0 핀) 추가(무료·로컬 군). SKILL.md 티어 표·파서 표·비교표·README·tier-rules에 xlsx·docx 티어와 `xlsxlocal`·`docxlocal` fused 토큰 반영.
- 별도 컨텍스트 코드 리뷰 보강(BLOCKING 2건 포함 9건): ①머리글·바닥글이 document.xml recall 사각지대에서 무경고 유실된 채 PASS로 위장하던 구멍을 파트별 추출(표·첫/짝수 페이지 변형 포함)+파트별 recall 검증으로 봉합 ②raw 집계가 w:tab·w:br를 구분자 없이 이어붙여 소프트 줄바꿈·탭이 있는 흔한 문서를 전부 오거부하던 결함을 공백 합류로 해소 ③그룹 숨김 열(min~max) 고지 전개 ④차트시트 등 openpyxl 로드 실패의 우아한 거부 ⑤`t="d"`(ISO 날짜 셀) 크래시 방지 ⑥미계산 수식 원문은 값 검증 대상이 아님을 한계로 명시 ⑦text 전략 표 미검출 메시지 분리 ⑧python-docx 하한 핀 ⑨죽은 코드 제거. 재검증(9건 전부 CONFIRMED) 후속 4건 추가 반영: w:noBreakHyphen(하이픈)·w:ptab(공백)·단락 중간 페이지/단 나눔(w:br type=page/column은 빈 문자열) 대칭 번역으로 오거부 3종 해소, w:sym(심볼 글리프)은 양쪽 관점이 모두 못 읽어 recall로도 안 잡히는 대칭 침묵 유실이라 존재 감지 시 거부로 전환. 최종 회귀 테스트 46종 전체 GREEN, 실문서 재실측 결과 불변.

## [3.20] - 2026-08-10

### 추가
- **`pdfplumber_parse.py` 독립 2엔진 교차 투표**: 기존 자가검증(격자↔좌표)은 pdfplumber 내부의 두 관점이라 열 경계 오인처럼 같은 상류 결함을 공유하는 오류를 통과시킨다(교란 주입 테스트로 한계 재현). 구현을 공유하지 않는 PyMuPDF `find_tables()`로 같은 표를 다시 추출해 표 개수·구조(행x열)·셀 내용을 셀 단위 대조하는 `crosscheck_with_fitz` 추가 — 두 독립 엔진이 같은 결과에 도달해야만 PASS. 교차 엔진 불일치도 경고로 집계되며, 경고 시 출력 미작성·기존 티어 승격 동작은 동일. PyMuPDF 미가용 환경에서는 교차 투표만 생략하고 그 사실을 출력에 명시한다(추가 의존성 없음: 이미 `assess_document.py` 의존성). 실측: 합성 결함 4종(공유 상류 결함·값 교체·표 누락 포함) 전부 검출, 달력형 학사일정 2p에서 세로 병합 월 라벨의 엔진 간 배치 차이 2건 검출(병합 거부의 독립 근거), 175p 행정 길라잡이(산문 혼합)에서 교차 불일치 142건으로 거부 보강(34.5초·비용 0), 교차 투표 오버헤드 2p 기준 약 0.6초(2026-08-10).
- 별도 컨텍스트 코드 리뷰 보강: 엔진 간 페이지 수가 다르면 zip 절단으로 초과 페이지의 표가 검증을 탈출하던 구멍 차단(BLOCKING), CropBox != MediaBox 문서에서 두 엔진 좌표계 차이(fitz=cropbox 원점, pdfplumber=mediabox 원점)로 인한 오거부를 mediabox 기준 평행이동으로 해소, fitz 런타임 오류는 불일치로 간주(fail-closed), 임포터(가짜) fitz 모듈 가드, 교차 투표 생략 시 경고 요약이 "불일치 0건"으로 오독되지 않게 표기 분리. 회귀 테스트 12종(공유 상류 결함·페이지 수·CropBox 포함) 전체 GREEN.

## [3.19] - 2026-08-10

### 추가
- **Tier 0 (결정론 우선 게이트) 신설**: 벡터 괘선으로 그려진 정형 표 + 텍스트 레이어 PDF(시간표·명렬표·집계표 등 행정 문서)는 페이지 수 티어보다 먼저 `parsers/pdfplumber_parse.py`(신규, 로컬·무료·비-LLM)를 시도한다. 격자 모델(`extract_tables`)과 좌표 모델(`extract_words`)을 셀 단위 양방향 대조하는 자가검증 내장 — 열 배정 오류·값 소실을 기계로 검출한다(교란 주입 테스트로 확인). 경고(셀 불일치·미배정 단어·병합 의심 셀·표 미검출) 시 **출력 파일을 만들지 않고** 기존 티어로 승격하므로 기존 동작을 해치지 않는다. 빈 셀은 빈 문자열로 보존, 표 밖 텍스트(제목·캡션)는 원문 위치 순서대로 보존, 병합(colspan/rowspan) 셀은 None 셀로 감지 즉시 경고. 실측 동기: 46p 시간표 PDF에서 클라우드 파서 2종이 권고됐으나 pdfplumber가 셀 647개를 약 1초·비용 0으로 누락·중복 없이 추출(2026-08-10).
- `requirements.txt`·`scripts/check_env.py`에 pdfplumber 추가(무료·로컬 군). SKILL.md 티어 표·파서 비교표·README·tier-rules.md에 t0 티어 반영.

### 수정
- **`assess_document.py`의 `table_hint` 휴리스틱 교체**: 파이프/탭 문자 카운트 → `page.get_drawings()` 벡터 선분(사각형 4변 포함) 교차 판정(수평·수직 각 3개 이상 상호 교차 = 격자). 구 휴리스틱은 괘선이 벡터 그래픽이지 문자가 아니라서 선으로 그린 표를 원천적으로 못 잡았다. 같은 위치의 선분 구간은 겹치거나 1pt 이내로 맞닿을 때만 병합하고(간격 보존) 교차 허용 오차를 1pt로 좁혀, 밑줄·단일 테두리 상자·2pt 간격 이중 테두리·정렬된 분리 카드 상자를 격자로 오판하지 않는다(별도 컨텍스트 코드 리뷰가 이중 테두리·카드 레이아웃 오탐을 실측으로 잡아 보강, 합성 PDF 양성 3종·음성 4종으로 재검증). 점선(대시) 괘선 표는 미검출로 기존 티어에 남는다(안전 방향 미탐, tier-rules 적용 경계 참조).
- **`recommend_parsers()`의 죽은 파라미터 `table_hint` 해소**: 계산만 되고 본문에서 참조되지 않던 값을 실제 사용 — `pdf` + `has_text_layer` + `table_hint`면 `pdfplumber`를 추천 선두에 배치.

## [3.18] - 2026-07-05

### 변경
- **최종 fused 파일명에 파서 조합 명시**: `_fused_v3.md` → `_fused_v3_<파서조합>.md`. 파일명만으로 어느 파서를 통합했는지 알 수 있도록, **실제로 내용이 반영된 파서**를 Primary부터 `+`로 나열(예: LlamaParse Primary+Upstage 패치 → `_fused_v3_llamaparse+upstage.md`, 단독 채택 → `_fused_v3_mistral.md`·`_fused_v3_hwpxlocal.md`). 단순 대조만 하고 병합하지 않은 파서는 제외. 파서 토큰은 개별 출력 접미사와 동일(`llamaparse`·`upstage`·`gemini`·`mistral`·`opendataloader`·`hwpxlocal`·`corepin`·`gvision`). <!-- sanitize: allow 파서 토큰 gemini -->
- SKILL.md: Step 4에 명명 규칙 신설, Step 6b에 보조 파서 반영 시 `+<파서>` rename 지침, Step 8에 저장 직전 파일명·반영 파서 일치 검증 추가.
- `.gitignore`: `*_fused_v3.md` → `*_fused_v3*.md`로 확장(파서 접미사 붙은 산출물도 무시).
- `scripts/normalize_odl.py`: 기본 출력 `_fused.md` → `_fused_v3_opendataloader.md`.
- README·gotchas·postprocess 참조 일괄 갱신.

## [3.17] - 2026-06-28

### 변경
- **Gemini·Mistral `latest` 모델 업데이트 재평가**(대표 PDF 3종: 텍스트PDF 187p·스캔양식 15p·수기 22p). 모델 버전: Gemini `2.5-flash`→**`3.5-flash`(thinking)**, Mistral OCR `2512`→**`ocr-4`**.
- `parsers/gemini_parse.py`: 기본 `thinking_budget=0` + `max_output_tokens=65536`으로 **장문 요약화 방지**(thinking이 켜지면 장문을 전사 대신 요약해 본문을 버리고 완결 위장). `text=None` 가드 + 1회 재시도, MAX_TOKENS 경고 추가. **`--thinking` 옵션** 신설(체크박스·한글이름 등 소형 보조 패치용으로 thinking 활성화).
- **Mistral ocr-4 헤딩 생성 추가**: 텍스트PDF에서 헤딩 5→76, 187p·17섹션 완전 전사. LlamaParse v2 크레딧 부족 시 ODL과 함께 폴백 Primary 후보로 격상(노이즈 strip + 글자 드리프트 패치 전제). SKILL.md 파서 비교표·tier-rules 반영.
- **Gemini 보조 역할 격상**: 체크박스(F→A)·한글이름·텍스트 패치 1순위 보조(thinking ON). 단 장문 Primary 금지, 본문 verbatim 정본 부적합(철자 무단교정 신규 회귀).

### 수정
- 부록 J의 "Mistral `carring→calling` 과잉교정" 사례를 **Gemini 오독으로 정정**(학생이 실제 `calling` 표기). 평가 보고서 부록 M에 반영.
- 정본 `02_파싱결과/…fused.md`(스캔 양식 검증본)에 혼입된 구 Gemini 2.5 자가생성 "요약 통계" 117줄 제거.
- gotchas.md: Gemini thinking 요약화·`text=None` 함정, 한글 파일명 NFC/NFD 정규화 함정, 백그라운드 `&`+`cd` 함정 추가.

> 결론: **Primary 순위는 대부분 유지**(텍스트PDF=LlamaParse v2, 스캔양식=Upstage+Mistral, 수기=GV+Opus 캐스케이드). 변화는 Gemini 장문 Primary 금지 명문화 + 보조 역할 재배치, Mistral 폴백 가치 상승. 상세: 비교평가 보고서 부록 M.

## [3.16] - 2026-06-25

### 변경
- LlamaParse v2 출력에 남는 `<page_number>...</page_number>` 태그를 제거하는 후처리 패턴 추가.
- medium 티어 다건 동시 파싱 시 rate limit(429) 회피를 위해 Upstage 동시 호출을 6~8건 이하로 권장.

## [3.15] - 2026-06-23

### 추가
- `score_transcription.py`: 정본 대비 CER/WER 정량 채점 스크립트(모델·방법 calibration용).
- `extract_vision_drafts.py`: 손글씨 캐스케이드 2단계용 Vision 드래프트 추출 스크립트.

### 변경
- 손글씨 캐스케이드 모델 순위를 "Opus ≈ Sonnet"에서 "Opus ≥ Sonnet"로 갱신(정량 검증 반영). repair 프롬프트에 클린 출력 규칙(주석 금지, 판독불가 `?`, 백지 빈 본문) 추가.

## [3.14] - 2026-06-17

### 추가
- `references/handwriting-cascade.md`: 손글씨 충실 전사 최고 방법(Vision → Claude 비전 캐스케이드) 워크플로우와 repair 프롬프트, 모델 비교, 속도.

## [3.13] - 2026-06-14

### 추가
- `parsers/gvision_parse.py`: Google Vision 손글씨 파서. 단어별 confidence를 제공해 오기를 보존하고 검증 표적을 좁힘.
- `scripts/diff_fidelity.py`: LLM 파서와 OCR 출력을 토큰 정렬해 환각·교정·오독 후보를 페이지별 육안 검증 표적으로 출력.
- `references/handwriting-ocr-engines.md`: 손글씨 충실 전사용 OCR 엔진 비교 서베이.

## [3.12] - 2026-06-12

### 추가
- 워크플로우에 Step 9(사후 절차) 신설: 매 작업 후 추가 교차검증 필요성을 5개 트리거로 점검.

## [3.11] - 2026-06-12

### 변경
- 비한국어·혼합 언어 자료에 Mistral 3자 교차검증을 적용하는 조건 정밀화(스캔 + 라틴계 외국어 조합에서 가치 큼, 숨김·가림 텍스트 의심 문서에는 Mistral 단독 금지).

## [3.10] - 2026-06-11

### 추가
- 손글씨 답안 등 충실 전사가 중요한 스캔 문서용 티어 규칙. 다페이지 시각 판독을 서브에이전트에 위임하는 패턴(이미지 누적 한도 회피).

## [3.9] - 2026-06-06

### 추가
- `parsers/hwpx_local_parse.py`: 로컬·무료 HWPX 파서. 자가검증 3종(단어 recall, 글자 멀티셋 recall, 객관식 마커 보존) 내장.

### 변경
- HWPX Primary를 유료 클라우드에서 무료 로컬(`hwpx_local`)로 전환. 이미지 내 텍스트·레이아웃·경고 시에만 Upstage 폴백. 변환 엔진을 독립 패키지 `hwpx-tomd` 단일 소스로 통일.

## [3.8.1] - 2026-06-02

### 변경
- Corepin을 "독자 파싱 엔진"이 아니라 형식별 OSS 백엔드 라우터로 정정. 스캔 양식에서 표·헤딩 구조가 소실되어 해당 티어 Primary로 부적합함을 확인(보조·비교용으로 유지).

## [3.8] - 2026-06-01

### 추가
- `parsers/corepin_parse.py`: 다포맷 단일 API 파서(텍스트 PDF, HWP/HWPX, Office, 스캔 OCR). 한국어 필터 SLM 포함.

## [3.7] - 2026-05-21

### 변경
- HWPX를 기본 티어 표에 정식 편입. 출판사 워크시트·시험지급 HWPX는 처음부터 docparse 경로로 직행(2단 레이아웃 선택지 누락 회피).

## [3.6] - 2026-05-14

### 변경
- OpenDataLoader 가드 강화: 텍스트 레이어가 있어도 출판 임베딩 폰트의 글리프 매핑이 깨지면 본문 숫자가 누락될 수 있으므로, ODL을 Primary로 채택하기 전 본문 숫자를 다른 파서와 대조하도록 명시.
- 학술·연구 보고서에서 LlamaParse v2 헤딩 위계가 불안정한 패턴과 챕터 표지 정리 규칙 추가.

## [3.5] - 2026-05-14

### 변경
- SKILL.md 본체를 핵심 워크플로우 + 의사결정 표로 축소하고, 상세 노하우를 `references/`로 분리(progressive disclosure). `tier-rules.md`, `postprocess.md`, `gotchas.md` 신설.

## [3.4] - 2026-05-14

### 변경
- `llamaparse_parse.py`의 custom prompt 주입 옵션을 `--instructions` 단일 이름으로 명확화.
- 분할·합본 챕터에서 H1이 2~4행으로 쪼개지는 패턴과 헤더 inline 디자인 아이콘 alt 정리 규칙 추가.

## [3.3] - 2026-05-14

### 변경
- `generate_alt_text.py`의 stdout 인코딩을 UTF-8로 강제해 Windows cp949 환경에서의 정지 방지.
- 짧고 무의미한 alt를 Gemini로 풍부화(접근성). 연속 챕터 H1 미니 TOC 제거 규칙 추가.

## [3.2] - 2026-05-14

### 추가
- 인포그래픽이 풍부한 인쇄용 책자의 잔여 노이즈 정리 7종 패턴.
- PyMuPDF 렌더링 + Gemini로 페이지별 한국어 상세 alt를 생성해 본문에 inline 보존(시각장애 사용자 접근성).
- `llamaparse_parse.py --instructions`로 agentic custom prompt 주입(접근성 우선 템플릿 포함).

## [3.1] - 2026-04-27

### 추가
- 시험지·고사 원안·평가지 카테고리 신설: 페이지 수와 무관하게 다파서 교차검증 필수(Gemini + Upstage + ODL + 정답표 매칭).
- 20페이지 이하 PDF에서 Claude의 시각 렌더링을 교차검증 최종 결정자로 활용.

## [3.0] - 2026-04-10

### 변경
- 전 티어 Primary를 LlamaParse v2 agentic으로 전환. Primary + Patch 퓨전(갭만 보충) 확립.
- 구 Semtools v1 제거(v2가 완전 대체). OpenDataLoader는 교차검증 + 크레딧 부족 시 폴백으로 재배치.

## [2.1] - 2026-04-07

### 변경
- 스캔 양식 표는 Gemini를 Primary·교차검증에 사용 금지. 동일 양식 다수는 합본 대신 개별 파싱 권장.

## [2.0] - 2026-03

### 변경
- 항상 3~4종을 모두 돌리던 방식에서, 사전 진단으로 티어별 1~4종을 고르는 적응형 선택으로 전환. 퓨전을 전체 재작성에서 Primary + Patch로 변경. OpenDataLoader 도입.

## [1.0]

### 추가
- 초기 버전. 다중 파서를 모두 실행한 뒤 결과를 전체 재작성으로 합치는 방식.
