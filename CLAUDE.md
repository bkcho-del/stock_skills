# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 대상 사용자 (Target Audience)

**한국 거주 개인 투자자** 를 기본 사용자로 상정한 투자 어시스턴트입니다.

- **기준 통화**: KRW (원화). 해외주식은 실시간 환산해 원화 기준으로 PF 가치·손익 표시
- **세제 기본값**: 한국 거주자·일반투자자 기준 (국내주식 비과세, 해외주식 양도세 22%, 배당세 15.4%)
- **매크로 지표**: KOSPI(^KS11), KOSDAQ(^KQ11), USD/KRW 를 기본 포함
- **한국 특화 테마**: K-배터리, K-반도체, K-바이오, K-방산, K-조선, K-콘텐츠, K-원전 등
- **규제 준수**: 대한민국 「자본시장과 금융투자업에 관한 법률」상 투자자문업·유사투자자문업 해당 회피. 모든 출력은 **개인 연구·학습 목적** 이며 투자 권유가 아님을 명시

미국·일본·SGX·홍콩·대만 등 해외 주식도 지원하지만, 기본 관점은 한국 투자자입니다.

## Design Philosophy

**이 시스템은 "자연어 우선(Natural Language First)" Agentic AI Pattern으로 설계되었습니다.**

사용자는 명령어나 파라미터를 외울 필요가 없습니다. 한국어로 의도를 전달하기만 하면, 오케스트레이터가 적절한 에이전트를 자율적으로 선택하고 실행합니다.

- "괜찮은 한국 주식 있어?" → Screener가 자율적으로 region/preset 결정하여 스크리닝
- "삼성전자 어때?" → Analyst가 밸류에이션 및 기술적 분석 수행 (005930.KS)
- "포트폴리오 괜찮을까?" → Health Checker가 사실과 수치를 제시, Strategist가 추천
- "2차전지 주식 뭐가 좋아?" → K-배터리 테마로 스크리닝
- "최신 뉴스 알려줘" → Researcher가 Grok API로 뉴스 및 센티먼트 조회

에이전트는 도구(tools/)를 사용해 데이터를 가져오고, 스스로 판단 및 정리하여 결과를 출력합니다.

## Project Overview

투자 어시스턴트 시스템입니다. Yahoo Finance API(yfinance), Grok API(xAI), Neo4j(GraphRAG)를 통합하여 자연어로 종목 탐색, 분석, 포트폴리오 관리, 리스크 평가를 수행합니다. Claude Code의 Agentic AI Pattern으로 동작합니다.

## Commands

```bash
# 테스트
python3 -m pytest tests/ -q

# 의존성 설치
pip install -r requirements.txt
```

에이전트가 자율적으로 도구를 호출하므로, 사용자가 스크립트를 직접 실행할 필요는 없습니다.

## Architecture

자세한 내용은 [docs/architecture.md](docs/architecture.md), [docs/neo4j-schema.md](docs/neo4j-schema.md)를 참조하세요.

```
Orchestrator (.claude/skills/stock-skills/)
  SKILL.md          - 라우팅 및 자율 제어
  routing.yaml      - 에이전트 선택 few-shot
  orchestration.yaml - 재시도 및 에스컬레이션

Agents (.claude/agents/)
  screener/     - 종목 탐색 및 스크리닝
  analyst/      - 종목 분석 및 밸류에이션 평가
  researcher/   - 뉴스, 센티먼트, 업계 동향
  health-checker/ - 포트폴리오의 사실 및 수치(판단하지 않음)
  strategist/   - 투자 판단 및 추천
  reviewer/     - 품질, 모순, 리스크 체크(멀티 LLM)

Tools (tools/)
  yahoo_finance.py - 주가 및 펀더멘털(src/data/yahoo_client/의 파사드)
  graphrag.py      - Neo4j 지식 그래프(src/data/graph_store/ + graph_query/의 파사드)
  grok.py          - Grok API 검색(src/data/grok_client/의 파사드)
  llm.py           - 멀티 LLM 호출(Gemini/GPT/Grok)
  currency.py      - 통화 환산(KRW 기준, src/data/currency의 파사드)
  portfolio_io.py  - 포트폴리오 CSV 읽기/쓰기(src/data/portfolio_io의 파사드)
  notes.py         - 투자 메모 읽기/쓰기(src/data/note_manager의 파사드)
  watchlist.py     - 워치리스트 읽기/쓰기(JSON 직접 I/O)

Data (src/data/)
  yahoo_client/  - yfinance 래퍼(24시간 JSON 캐시)
  grok_client/   - Grok API(xAI) 래퍼
  graph_store/   - Neo4j 쓰기(dual-write)
  graph_query/   - Neo4j 읽기
  context/       - 자동 컨텍스트 주입
  history/       - 실행 이력 저장소
  note_manager   - 투자 메모 관리
  common.py      - 공통 유틸리티(is_etf, safe_float 등)
  ticker_utils.py - 티커 추론(통화/지역 매핑, .KS/.KQ 포함)
  portfolio_io.py - 포트폴리오 CSV 읽기/쓰기
  currency.py    - 통화 환산(KRW 기본, 다중통화 PF 지원)

Config: .claude/agents/screener/examples.yaml (regions, themes, presets, few-shot)
Rules:  .claude/rules/ (development, workflow, testing)
Docs:   docs/ (architecture, neo4j-schema, data-models)
```

## Post-Implementation Rule

**기능 구현 후에는 반드시 아래 항목을 확인 및 업데이트할 것.**

- 에이전트 정의: 해당 `agent.md` + `examples.yaml`
- 라우팅: `routing.yaml`의 triggers/examples
- 문서: `CLAUDE.md`, `README.md`, `docs/architecture.md`
- 테스트: `python3 -m pytest tests/ -q`로 모든 테스트 PASS 확인
