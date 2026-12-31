# 가보샤

논문도 여비도 없는 학생이 갈 수 있는 국제학회를 찾는 도구

- 범위: BK21 우수국제학술대회 목록의 컴퓨터 분야 184곳 전부 (2026.12.28 확인)
- 결과: 123곳에 논문 없이 신청할 수 있는 학생 지원 149개. 학부생 가능 114곳 / 여비 지원 88곳
- 시기: 방학 중에 열리는 학회 37곳 / 학기 중 35곳 / 시험 기간과 겹치는 학회 34곳 (서울대 학사일정 기준)
- 바로 열기: https://j1wanseo.github.io/gabosha/
- 사용: 위 주소 또는 `index.html` 파일 하나를 열면 됨. 설치와 로그인 없음

| 조건을 고르면 마감 순서로 나옴 | 학회를 고르면 할 일과 근거 문장이 나옴 |
|---|---|
| ![목록 화면](docs/list.png) | ![학회 화면](docs/detail.png) |

## 사용 방법

1. 논문 유무, 전공, 학년, 시기, 지원, 지역, 분야 고르기. 시기는 '방학 중' 또는 '시험 기간 제외'
2. 학회를 눌러 받는 것, 조건, 공식 문장 확인. 신청 전에 '공식 페이지 열기'로 다시 확인
3. Timeline 순서대로 준비. 추천서가 필요하면 교수님께 먼저 부탁
4. 'Edu로 지원 글 준비'의 글을 ChatGPT에 붙여 넣기. 질문과 점검만 하고 대신 쓰지 않음. 학회가 AI 사용을 금지하면 중단

## 만든 방법

| 순서 | 맡은 쪽 | 스크립트 | 결과 |
|---|---|---|---|
| 1. 찾기 | ChatGPT Edu (Codex, 웹 검색) | `survey.py`, `survey_common.py` | 149곳에서 254개 발견 |
| 2. 대조 | 코드 | `verify.py` | 옮긴 문장이 공식 페이지에 있는 245개만 통과 |
| 3. 두 번 읽기 | ChatGPT Edu (웹 검색 끔) | `eligibility.py`, `compare.py` | 255개 판정, 두 답 96.5% 같음 |
| 4. 원문 재확인 | Claude Code | `app/src/checked.json`, `app/src/covers.json`, `app/src/partial.json` | 28개 수정, 이유는 `why` 칸. 여비, 숙박, 등록비, 식사 중 무엇을 주는지는 공식 문장과 함께 기록 |
| 표본 확인 | 사람 | `make_check.py` | 무작위 20개를 공식 페이지와 비교, 20개 일치 |
| 5. 화면 | 코드 (Claude Code의 도움) | `tags.py`, `terms.py`, `build_data.py`, `build_app.py` | 키워드와 시기를 붙여 `index.html` 생성 |

- Edu가 낸 답은 고치지 않고 `survey/`에 그대로 둠. 근거 문장은 모두 원문과 대조
- 두 번 읽어도 남는 오류가 있음. 예: "Everyone is welcome to apply"를 전공 무관으로 판정했으나 다음 문장은 컴퓨터 전공 학생 우선

## 다른 학과 목록으로 다시 조사하기

준비: Python 3, Node.js, Google Chrome, Codex CLI (Edu 계정으로 로그인. 다른 폴더에 로그인했다면 `EDU_CODEX_HOME`에 그 폴더 지정)

```bash
# 1. source/bk21_cs.json 을 새 목록으로 교체: [{"code": "...", "abbr": "...", "name": "...", "bk_if": 0}]
#    survey/ 안의 지난 결과는 다른 곳으로 옮기기
python3 scripts/survey.py 1 184 8          # 학회마다 Edu에 물음
python3 scripts/verify.py                  # 공식 페이지를 받아 문장 대조
python3 scripts/eligibility.py 1 60 8 run1     # 첫 번째 판독
python3 scripts/eligibility.py 1 60 8 second   # 질문을 바꾼 두 번째 판독
python3 scripts/compare.py show            # 답이 다른 항목 보기 → 원문을 읽고 app/src/checked.json 에 기록
python3 scripts/event_check.py             # 날짜와 장소 대조
python3 scripts/make_places.py             # 도시 좌표 (GeoNames cities15000.txt 필요, app/vendor/geonames/)
python3 scripts/build_data.py
pip install fonttools brotli && python3 scripts/build_app.py
```

- `python3 scripts/next_edition.py`: 다음 회차 공고가 열렸는지 확인
- `python3 scripts/make_check.py`: 사람이 확인할 표본 20개 뽑기
- `python3 scripts/tags.py`: 키워드와 원래 글을 나란히 보기. 새 표현은 이 파일의 사전에 추가
- `scripts/terms.py`: 다른 학교라면 개강, 종강, 방학, 시험 기간 날짜를 바꾸기

## 알아 둘 점

- 신청 자격은 학회가 정함. 이 자료는 2026.12.28에 읽은 공식 페이지 기준이며 틀린 곳이 있을 수 있음
- 방학과 시험 기간은 서울대 학사일정과 시험 기간 셔틀 운행 공지 기준. 2027학년도는 발표 전이라 추정. 시험 날짜는 수업마다 다름
- 지난 회차 공고는 지난 회차라고 표시. 다음 회차에서 조건이 바뀔 수 있음
- 자동 접속을 막은 페이지는 결과에 없음
- 받아 둔 웹페이지 사본은 저작권 때문에 넣지 않음. `verify.py`가 다시 받음
- 인용문 속 담당자 메일 주소는 `[email]`로 가림

## 출처와 사용 조건

- 코드: MIT License
- 학회 목록: BK21 우수국제학술대회 목록 (컴퓨터 분야)
- 인용한 문장: 각 학회 공식 페이지. 주소는 항목마다 표시
- 지도 Natural Earth / 도시 좌표 GeoNames (CC BY 4.0) / 글꼴 Wanted Sans (OFL, `app/vendor/font/OFL.txt`)
