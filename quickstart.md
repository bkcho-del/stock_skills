# Quickstart — stock-skills (한국 투자자용)

자연어로 말 걸면 종목 탐색·분석·포트폴리오 관리·리스크 평가를 **Claude Code 가 자율 실행** 하는 투자 어시스턴트. 한국 거주 개인투자자를 기본 대상으로 설계되었습니다.

---

## 5분 만에 시작하기

### 1. 필수 요건

- **Claude Code** (claude.ai/code) — 본 시스템의 런타임. 없으면 동작 안 함
- **Python 3.10+** — 도구 실행용
- **Anthropic 구독** — Claude Code 사용에 필요

### 2. 설치

```bash
git clone <repo>
cd stock_skills

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

의존성: `yfinance`, `pyyaml`, `numpy`, `pandas`, `requests`, `python-dotenv`

### 3. 포트폴리오 등록 (선택)

`data/portfolio.csv` 에 본인 보유 종목 기재:

```csv
symbol,shares,cost_price,cost_currency,purchase_date,memo
005930.KS,100,70000,KRW,2024-01-15,삼성전자
AAPL,10,180.50,USD,2023-12-01,애플
373220.KS,30,420000,KRW,2024-02-10,LG에너지솔루션
```

- `symbol` 접미사: 코스피 `.KS`, 코스닥 `.KQ`, 미국 없음, 일본 `.T`, 싱가폴 `.SI`, 홍콩 `.HK` 등
- `cost_currency`: 다중 통화 OK (KRW/USD/JPY 혼합 가능). 자동으로 원화 환산

### 4. Claude Code 에서 자연어로 호출

```
"괜찮은 한국 주식 있어?"          → Screener 가 자율 스크리닝
"삼성전자 어때?"                  → Analyst 가 005930.KS 분석
"2차전지 주식 뭐가 좋아?"         → K-배터리 테마 검색
"포트폴리오 괜찮아?"              → Health Checker + Strategist
"원화 강세면 내 PF 어때?"         → 환위험 시뮬레이션
"최신 뉴스 알려줘"                → Researcher (Grok API)
"메모해 둬"                      → 투자 메모 저장
```

---

## 선택 설정

### 환경 변수 (모두 선택 사항)

```bash
# Grok API (X/Twitter 센티먼트)
export XAI_API_KEY=xai-...

# Gemini·OpenAI (멀티 LLM 리뷰)
export GEMINI_API_KEY=AIzaSy...
export OPENAI_API_KEY=sk-proj-...

# Neo4j GraphRAG (이력·컨텍스트 축적)
export NEO4J_URI=bolt://localhost:7687
export NEO4J_MODE=full  # off / summary / full
```

미설정이라도 기본 동작은 가능합니다 (graceful degradation).

### Neo4j 실행

```bash
docker compose up -d
```

지식 그래프에 과거 분석·거래·리서치가 축적되어, "전에 조사한 반도체 관련 종목" 같은 벡터 검색도 가능해집니다.

---

## 지금까지 적용된 한국 환경 특화 내용

### ✅ Phase 1 — 핵심 한국화

| 항목 | 위치 | 내용 |
|:---|:---|:---|
| **한국 매크로 지표** | [src/data/yahoo_client/macro.py](src/data/yahoo_client/macro.py) | KOSPI(`^KS11`), KOSDAQ(`^KQ11`), USD/KRW(`KRW=X`), NASDAQ 추가 |
| **한국 세율 테이블** | [.claude/agents/strategist/examples.yaml](.claude/agents/strategist/examples.yaml) | 해외주식 22% (연 250만원 공제), 국내 비과세/대주주 27.5%, 배당 15.4%, 거래세·수수료 |
| **규제 면책 문구** | 6개 `.claude/agents/*/agent.md` | 자본시장법·유사투자자문업 해당 회피. "⚠️ 개인 연구 목적, 투자 권유 아님" |

### ✅ Phase 2 — UX 향상

| 항목 | 위치 | 내용 |
|:---|:---|:---|
| **한국 특화 테마 7종** | [.claude/agents/screener/examples.yaml](.claude/agents/screener/examples.yaml) | K-배터리, K-반도체, K-바이오, K-방산, K-조선, K-콘텐츠, K-원전 + 대표 종목 코드 |
| **통화 환산 모듈** | [src/data/currency.py](src/data/currency.py) | `portfolio_value_in_base()` — 다중 통화 PF 를 원화로 환산 |
| **도구 파사드** | [tools/currency.py](tools/currency.py) | 에이전트용 얇은 래퍼 |
| **환위험 판단** | [.claude/agents/strategist/agent.md](.claude/agents/strategist/agent.md) | 원/달러·원/엔 변동 영향, "원화 강세 시나리오" few-shot |

### ✅ Phase 3 — 문서

| 항목 | 위치 | 내용 |
|:---|:---|:---|
| **대상 사용자 명시** | [CLAUDE.md](CLAUDE.md) | "한국 거주 개인 투자자" 전제, 기준 통화 KRW, 세제·규제 요약 |
| **한국 셋업 가이드** | [README.md](README.md) | 한국 투자자 기본 설정 섹션, 한국 주식 중심 사용 예시 |
| **데이터 모델 보강** | [docs/data-models.md](docs/data-models.md) | 한국 세제 스키마·매크로 지표·portfolio.csv 다중 통화 |

### ✅ 기존부터 구현된 한국 지원

- `.KS`/`.KQ` 접미사 인식 → [src/data/ticker_utils.py](src/data/ticker_utils.py)
- 코스피·코스닥 1주 단위 매매 (한국어 에러 메시지)
- `kr` region + `"South Korea"`·`"KRW"` 매핑
- Screener 의 kr region few-shot 예시

---

## 자주 쓰는 명령 패턴

### 종목 탐색

```
"저평가 코스피 주식 찾아줘"       → value preset, kr region
"K-방산주 추천해줘"              → k-defense 테마
"역추세 후보 있어?"              → contrarian mode
"AI 테마로 괜찮은 거"            → ai 테마
```

### 종목 분석

```
"삼성전자 밸류에이션"            → PER/PBR/ROE/배당 평가
"에코프로비엠 저평가 정도"       → value_score 0~100점
"SOXL 같은 ETF 어때?"           → ETF 전용 평가 (보수율·AUM)
"LG에너지솔루션 역추세 가능?"    → RSI·BB·펀더 복합 판정
```

### 포트폴리오

```
"PF 괜찮아?"                    → 건전성 체크 (RSI, 크로스, 손익)
"폭락하면 어떻게 돼?"            → 스트레스 테스트 (VaR, 시나리오 손실)
"섹터 편향 확인해줘"             → 구조 분석 (HHI, 섹터·통화·지역 비중)
"원화 강세면?"                  → 환위험 시뮬레이션
"이번에 익절할까?"               → 세금 포함 what-if (한국 해외주식 22%)
```

### 리서치

```
"지금 장세 어때?"               → 시황 체크 (KOSPI·VIX·환율)
"반도체 업계 동향"              → 업계 리서치 (Grok API)
"NVDA 최근 뉴스"                → 종목 심층 리서치
"지금 뜨는 테마는?"              → 트렌드 검출
```

### 기록

```
"배움 기록해줘: RSI 75에서 매수하지 말 것"   → lesson 저장
"삼성전자 100주 샀어 @70000"                → 거래 기록
"워치리스트에 카카오 추가"                   → 워치리스트
"sync 해줘"                                 → GraphRAG 동기화
```

---

## 테스트

```bash
python3 -m pytest tests/ -q
```

약 979개 테스트, 실행 시간 ~4초. 외부 API 호출 없음 (전부 모킹).

---

## 트러블슈팅

| 증상 | 원인 | 해결 |
|:---|:---|:---|
| "yfinance not found" | 의존성 미설치 | `pip install -r requirements.txt` |
| Neo4j 접속 에러 | Docker 미기동 | `docker compose up -d` 또는 `NEO4J_MODE=off` |
| Grok API rate limit | API 키 한도 | 미사용 시 자동으로 WebSearch 폴백 |
| 환율 조회 실패 | yfinance 일시 오류 | 자동으로 `None` 반환, graceful degradation |
| 한글 입력이 인식 안 됨 | 과거 캐시 | `data/cache/` 삭제 후 재실행 |

---

## 참고 문서

- 아키텍처 상세: [docs/architecture.md](docs/architecture.md)
- Neo4j 스키마: [docs/neo4j-schema.md](docs/neo4j-schema.md)
- 데이터 모델 (세제·통화 포함): [docs/data-models.md](docs/data-models.md)
- 개발 규칙: [.claude/rules/development.md](.claude/rules/development.md)
- 워크플로우: [.claude/rules/workflow.md](.claude/rules/workflow.md)

## 면책

본 도구는 **개인 연구·학습 목적** 이며, 대한민국 「자본시장과 금융투자업에 관한 법률」상 **투자 권유·유사투자자문업에 해당하지 않습니다**. 모든 투자 판단과 책임은 이용자 본인에게 있습니다. 자세한 사항은 [README.md 의 면책 사항](README.md#면책-사항-한국-법규-준수) 참조.
