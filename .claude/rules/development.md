# 개발 규칙

## 언어·의존성

- Python 3.10+
- 주요 의존: yfinance, pyyaml, numpy, pandas, pytest, requests, python-dotenv
- Grok API 사용 시 `XAI_API_KEY` 환경변수 설정 (미설정이어도 동작)
- Gemini API 사용 시 `GEMINI_API_KEY` 환경변수 설정 (미설정이어도 동작)
- OpenAI API 사용 시 `OPENAI_API_KEY` 환경변수 설정 (미설정이어도 동작)
- Neo4j 쓰기 깊이는 `NEO4J_MODE` 환경변수로 제어: `off`/`summary`/`full` (기본값: 접속 가능하면 `full`)
- TEI 벡터 검색은 `TEI_URL` 환경변수로 제어 (기본값: `http://localhost:8081`). 미기동 시 벡터 검색 스킵
- Linear 연동은 `LINEAR_ENABLED=on` 으로 활성화 (기본값: off)

## 코딩 규약

### 도구 계층 (tools/)
- 얇은 파사드. `src/data/` 의 함수를 re-export만 한다
- 판단 로직을 포함하지 않는다
- `try/except ImportError` 로 `HAS_*` 플래그를 설정하고 graceful degradation

### 에이전트 계층 (.claude/agents/)
- `agent.md` — 역할, 판단 프로세스, 사용 도구, 출력 방침
- `examples.yaml` — few-shot (intent → steps → reasoning)
- 에이전트가 판단, 계산, 정형을 전부 담당

### 데이터 계층 (src/data/)
- 데이터 취득은 반드시 `src/data/yahoo_client/` 를 경유 (yfinance 직접 호출 금지)
- yahoo_client는 모듈 함수 (클래스가 아님)
- 배당 수익률 정규화: `_normalize_ratio()` 가 값 > 1 인 경우 100으로 나눠 비율로 변환
- 데이터 모델 정의: `docs/data-models.md` 참고

### 공통 유틸리티 (src/data/)
- common.py, ticker_utils.py, portfolio_io.py 는 src/data/ 에 배치
- 판단 로직은 에이전트가 담당한다 (src/data/ 는 순수 데이터 조작만)

## 테스트

- `python3 -m pytest tests/ -q` 로 전체 테스트 실행 (약 979 테스트, ~4초)
- `tests/conftest.py` 에 공통 픽스처: `stock_info_data`, `stock_detail_data`, `price_history_df`, `mock_yahoo_client`
- `tests/conftest.py` 에 autouse `_block_external_io` 픽스처: Neo4j/TEI/Grok을 전체 테스트에서 자동 모킹
- `tests/fixtures/` 에 JSON/CSV 테스트 데이터 (Toyota 7203.T 기반)
- 테스트 파일은 `tests/core/`, `tests/data/` 에 기능별로 배치

## Git 워크플로우

개발 플로우(Worktree 생성→설계→구현→테스트→리뷰→결합 시험→머지)는 [workflow.md](workflow.md) 참고.

- 브랜치명: `feature/kik-{NNN}-{short-desc}`
- 워크트리: `~/stock-skills-kik{NNN}`

## 파일 구성 가이드라인

### 크기 상한
- 프로덕션 코드: 400행 이하 권장, 500행에서 분할 검토
- 테스트: 600행 이하 권장
- 에이전트 정의: agent.md는 간결하게, examples.yaml은 20예 정도

### 새 모듈 배치
- 도구 파사드 → tools/ (데이터 조작만, 판단 금지)
- 에이전트 정의 → .claude/agents/<name>/ (agent.md + examples.yaml)
- 데이터 취득/저장 → src/data/{yahoo_client,graph_store,graph_query,history,context}/
- 공통 유틸리티 → src/data/ (common.py, ticker_utils.py, portfolio_io.py)
- 테스트 → tests/{core,data}/ (src/ 와 1:1 대응)

## 문서 구성

- `docs/architecture.md` — 시스템 아키텍처 (Agentic AI Pattern, Mermaid 다이어그램)
- `docs/neo4j-schema.md` — Neo4j 스키마 레퍼런스 (노드 타입, 관계)
- `docs/data-models.md` — stock_info / stock_detail dict 스키마 정의

## 자동 컨텍스트 주입

- `src/data/context/` — 컨텍스트 취득 엔진 (심볼 검출 + 그래프 상태 판정)
- `tools/graphrag.py` 의 `get_context()` 경유로 에이전트가 취득
- Neo4j 미접속 시 graceful degradation

## gitignore 대상

- `data/cache/` — 종목별 JSON 캐시 (TTL 24시간)
- `data/watchlists/` — 워치리스트 데이터
- `data/screening_results/` — 스크리닝 결과
- `data/notes/` — 투자 메모 데이터
- 포트폴리오 데이터: `data/portfolio.csv`
