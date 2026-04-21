# Architecture

## System Overview

자연어 우선 투자 분석 시스템입니다. Agentic AI Pattern으로 설계되어 있습니다.
사용자는 한국어로 의도를 전달하기만 하면, 오케스트레이터가 적절한 에이전트를 자율적으로 선택 및 실행합니다.

Claude Code Skills로 동작하며, Yahoo Finance API (yfinance) + Grok API (X/Web 검색) + Neo4j (GraphRAG) + 멀티 LLM (Gemini/GPT/Grok)을 통합합니다.

---

## Layer Architecture

```mermaid
graph TD
    User["사용자(자연어)"]

    subgraph Orchestrator["Orchestrator (.claude/skills/stock-skills/)"]
        SKILL["SKILL.md"]
        ROUTE["routing.yaml"]
        ORCH["orchestration.yaml"]
    end

    subgraph Agents[".claude/agents/"]
        SCR["Screener<br/>종목 탐색"]
        ANA["Analyst<br/>밸류에이션"]
        RES["Researcher<br/>뉴스/센티먼트"]
        HC["Health Checker<br/>PF의 사실/수치"]
        STR["Strategist<br/>투자 판단/추천"]
        REV["Reviewer<br/>품질/리스크 체크"]
    end

    subgraph Tools["tools/"]
        YF["yahoo_finance.py"]
        GR["graphrag.py"]
        GK["grok.py"]
        LLM["llm.py"]
    end

    subgraph Data["src/data/"]
        YC["yahoo_client/"]
        GC["grok_client/"]
        GS["graph_store/"]
        GQ["graph_query/"]
        CTX["context/"]
    end

    User --> Orchestrator
    Orchestrator --> Agents
    Agents --> Tools
    Tools --> Data
```

---

## Data Flow

```
1. 사용자 발화(자연어)
   ↓
2. Orchestrator (SKILL.md)
   ├─ routing.yaml로 의도 -> 에이전트 판정
   ├─ 기록계(메모/매매 기록) -> 직접 실행 (action: direct)
   └─ 분석계 -> 에이전트를 서브 에이전트로 기동
   ↓
3. Agent (agent.md + examples.yaml)
   ├─ GraphRAG로 과거 컨텍스트 조회
   ├─ tools/ 경유로 데이터 조회
   ├─ 자율적으로 판단, 계산, 정리
   └─ 투자 판단을 동반하는 출력 -> Reviewer 자동 삽입
   ↓
4. Tools (tools/*.py)
   ├─ yahoo_finance: yfinance + 24시간 JSON cache
   ├─ graphrag: Neo4j GraphRAG (dual-write)
   ├─ grok: Grok API (X/Web 검색)
   └─ llm: Gemini/GPT/Grok (멀티 LLM 리뷰)
   ↓
5. 결과 표시 + GraphRAG에 자동 축적
   ↓
6. Orchestration (orchestration.yaml)
   ├─ 0건 -> 조건 완화 후 재시도
   ├─ Reviewer FAIL -> 반려
   └─ 상한 도달 -> 현 상태의 결과 제시
```

---

## Design Principles

### 1. Natural Language First
사용자 인터페이스는 자연어입니다. `routing.yaml`이 모든 입구가 됩니다. 에이전트가 자율적으로 파라미터를 결정합니다.

### 2. Agentic AI Pattern
- **Orchestrator** (SKILL.md): 어느 에이전트를 호출할지 결정
- **Agents** (agent.md): 판단, 계산, 정리를 자율 실행
- **Tools** (tools/): 데이터 조회만 담당. 판단하지 않음
- **Few-shot** (examples.yaml): 에이전트의 행동을 샘플로 제시

### 3. Dual-Write Pattern (JSON master + Neo4j view)
- JSON 파일이 master 데이터 소스(항상 쓰기 성공)
- Neo4j는 view(검색 및 연관성 용도). try/except로 graceful degradation
- Neo4j가 다운되어도 모든 기능이 동작

### 4. Multi-LLM Review
Reviewer 에이전트가 세 가지 LLM(GPT/Gemini/Claude)을 병렬 실행하여 서로 다른 관점에서 리뷰합니다. API 키 미설정 시에는 모두 Claude로 실행합니다(graceful degradation).

### 5. Self-Healing Orchestration
orchestration.yaml에 기반한 자율 수정 루프입니다. 스크리닝 0건 -> 조건 완화, Reviewer FAIL -> 반려. 사용자에게 묻는 것은 매매의 최종 실행뿐입니다.

---

## Agent Summary

| 에이전트 | 역할 | 사용 도구 | 기본 LLM |
|:---|:---|:---|:---|
| Screener | 종목 탐색 및 스크리닝 | yahoo_finance | Claude |
| Analyst | 밸류에이션 및 저평가도 판정 | yahoo_finance, graphrag | Claude |
| Researcher | 뉴스, 센티먼트, 업계 동향 | grok, graphrag | Grok |
| Health Checker | 포트폴리오의 사실 및 수치(판단하지 않음) | yahoo_finance, graphrag | Claude |
| Strategist | 투자 판단 및 추천 | yahoo_finance, graphrag | Claude |
| Reviewer | 품질, 모순, 리스크 체크 | llm, graphrag | GPT+Gemini+Claude |

## Tool Summary

| 도구 | 소스 | 역할 |
|:---|:---|:---|
| yahoo_finance.py | src/data/yahoo_client/ | 주가, 펀더멘털, 스크리닝 |
| graphrag.py | src/data/graph_store/ + graph_query/ | Neo4j 지식 그래프 |
| grok.py | src/data/grok_client/ | Grok API(X/Web 검색) |
| llm.py | (직접 API 호출) | Gemini/GPT/Grok 멀티 LLM |
