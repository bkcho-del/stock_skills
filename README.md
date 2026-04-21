# stock-skills

> **이 버전에서는 Agentic AI Pattern**으로 구성되어 AI가 자율적으로 도구 선택, 파라미터 결정, 실행, 리뷰를 수행하는 구조로 만들어졌습니다.

투자 어시스턴트 시스템입니다. Agentic AI Pattern으로 설계되어, 자연어로 말을 걸기만 하면 종목 탐색, 분석, 포트폴리오 관리, 리스크 평가가 자동으로 실행됩니다.

## 한국 투자자 기본 설정

본 프로젝트는 **한국 거주 개인 투자자** 를 기본 사용자로 상정합니다:

- **기준 통화**: KRW (원화). 다중 통화 PF 도 원화 기준으로 환산 표시
- **대상 시장**: 코스피(`.KS`)·코스닥(`.KQ`) 우선, 해외주식(`.T`/`.SI`/미국 등)도 지원
- **세제**: 해외주식 양도세 22% (연 250만원 공제), 배당 15.4%, 국내 일반투자자 비과세를 기본 가정
- **매크로 지표**: KOSPI, KOSDAQ, USD/KRW 를 시황 디폴트에 포함
- **한국 특화 테마**: K-배터리, K-반도체, K-바이오, K-방산, K-조선, K-콘텐츠, K-원전
- **규제**: 「자본시장과 금융투자업에 관한 법률」 상 유사투자자문업 해당 회피. 모든 출력은 **개인 연구·학습 목적**

## 시스템 요구사항

- **[Claude Code](https://claude.ai/code)** - 본 시스템의 런타임입니다. SKILL.md를 오케스트레이터로 로드하여 에이전트를 자율적으로 실행 및 제어합니다. Claude Code 없이는 동작하지 않습니다
- **Python 3.10+** - 도구(tools/) 실행 환경
- **Anthropic 구독** - Claude Code 이용에 필요

## 셋업

```bash
pip install -r requirements.txt
```

의존성: yfinance, pyyaml, numpy, pandas, requests, python-dotenv

### 환경 변수

```bash
# Grok API(X 센티먼트 분석, 선택)
export XAI_API_KEY=xai-xxxxxxxxxxxxx

# Gemini API(멀티 LLM 리뷰, 선택)
export GEMINI_API_KEY=AIzaSy...

# OpenAI API(멀티 LLM 리뷰, 선택)
export OPENAI_API_KEY=sk-proj-...

# Neo4j(GraphRAG, 선택)
export NEO4J_URI=bolt://localhost:7688
export NEO4J_MODE=full  # off/summary/full
```

모두 선택 사항입니다. 미설정 시에도 기본값으로 동작합니다.

## 사용법

자연어로 말을 걸기만 하면 됩니다:

```
"괜찮은 한국 주식 있어?"      -> Screener가 kr region 자율 스크리닝
"삼성전자 어때?"             -> Analyst가 005930.KS 밸류에이션 분석
"2차전지 주식 뭐가 좋아?"    -> K-배터리 테마 스크리닝
"K-방산주 분석해줘"          -> 한화에어로스페이스 등 방산주 분석
"최신 뉴스 알려줘"           -> Researcher가 Grok API로 뉴스 조회
"포트폴리오 괜찮아?"         -> Health Checker가 수치를 제시하고 Strategist가 추천
"원화 강세면 내 PF 어때?"    -> 환위험 시뮬레이션
"폭락하면 어떻게 돼?"        -> Health Checker가 스트레스 테스트 실행
"메모해 둬"                 -> 투자 메모를 바로 저장
```

## 아키텍처

```
Orchestrator (.claude/skills/stock-skills/)
  ├─ SKILL.md          - 라우팅 및 자율 제어
  ├─ routing.yaml      - 에이전트 선택 few-shot
  └─ orchestration.yaml - 재시도 및 에스컬레이션

Agents (.claude/agents/)
  ├─ screener/      - 종목 탐색(region/preset/theme 자율 결정)
  ├─ analyst/       - 밸류에이션, 저평가도, ETF 평가
  ├─ researcher/    - 뉴스, 센티먼트, 업계, 시황
  ├─ health-checker/ - 포트폴리오의 사실 및 수치(판단하지 않음)
  ├─ strategist/    - 투자 판단 및 추천(다른 에이전트 결과 통합)
  └─ reviewer/      - 품질 및 리스크 체크(GPT+Gemini+Claude 병렬 리뷰)

Tools (tools/)
  ├─ yahoo_finance.py - 주가 및 펀더멘털
  ├─ graphrag.py      - Neo4j 지식 그래프
  ├─ grok.py          - Grok API(X/Web 검색)
  ├─ currency.py      - 통화 환산(KRW 기본)
  └─ llm.py           - 멀티 LLM(Gemini/GPT/Grok)

Data (src/data/) - yahoo_client, grok_client, graph_store, graph_query, common, ticker_utils, portfolio_io, currency
```

자세한 내용은 [docs/architecture.md](docs/architecture.md)를 참조하세요.

## Neo4j 지식 그래프(옵션)

에이전트 실행 이력을 Neo4j에 축적하여, 과거의 분석, 거래, 리서치를 횡단 검색할 수 있습니다.

```bash
docker compose up -d
```

Neo4j 미연결 시에도 모든 기능이 정상 동작합니다(graceful degradation).

## 테스트

```bash
python3 -m pytest tests/ -q   # 약 979 테스트 (~4초)
```

## 면책 사항 (한국 법규 준수)

본 소프트웨어는 **개인 연구·학습·자기 판단을 지원하는 목적** 이며, 다음을 명시합니다:

- **투자 권유 아님**: 본 소프트웨어의 출력은 대한민국 「자본시장과 금융투자업에 관한 법률」상 **투자 권유가 아니며**, 특정 종목의 매수·매도를 권유하지 않습니다.
- **유사투자자문업 비해당**: 본 소프트웨어는 불특정 다수에게 유상·무상으로 투자조언을 제공하지 않으며, 이용자 본인의 개인적 사용만을 전제로 합니다.
- **투자 성과 비보장**: 제공된 정보·분석·스코어·리뷰는 참고 정보일 뿐, **투자 성과를 보장하지 않습니다**.
- **이용자 책임**: 본 소프트웨어의 출력에 기반한 투자 판단은 모두 이용자 본인의 책임 하에 이루어져야 합니다.
- **면책**: 개발자는 본 소프트웨어의 이용으로 인해 발생한 어떠한 손해에 대해서도 책임지지 않습니다.
- **세제·수수료 정보의 일반성**: 제공되는 한국 세제(양도세 22% 등) 및 수수료 수치는 2024년 기준 일반적 사례이며, 개별 상황(대주주 여부, 금투세 도입, 증권사·거래소별 차이)에 따라 다를 수 있습니다. 실제 세무·매매 비용은 세무 전문가와 증권사에 확인하세요.

## 라이선스

MIT License. 자세한 내용은 [LICENSE](LICENSE)를 참조하세요.
