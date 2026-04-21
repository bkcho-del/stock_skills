---
name: stock-skills
description: 투자 어시스턴트. 자연어 의도를 판정하고 6개 에이전트(screener/analyst/health-checker/researcher/strategist/reviewer)로 분배한다.
user_invocable: true
---

# Stock Skills Orchestrator

사용자의 자연어 입력을 해석하여 적절한 에이전트로 라우팅한다.

## Routing

1. `routing.yaml` 을 참조해 사용자 의도에 가장 가까운 example 에서 에이전트를 선정한다
2. 단일 에이전트(`agent`) → 그 에이전트를 서브 에이전트로 기동
3. 복수 에이전트(`agents`) → 배열 순서대로 서브 에이전트를 연쇄 기동하고, 결과를 통합
4. 해당 패턴 없음 → `agents` 섹션의 `role` 과 `triggers` 로 유연하게 판정

## Execution

에이전트는 반드시 **Agent 도구로 서브 에이전트로 기동**한다. 직접 agent.md 를 읽어 실행해서는 안 된다.

```
Agent({
  description: "<에이전트명>: <태스크 개요>",
  prompt: "<agent.md 내용> + <examples.yaml 내용> + <사용자 입력> + <컨텍스트>"
})
```

- 서브 에이전트의 prompt에 agent.md와 examples.yaml 내용을 포함시킨다
- 서브 에이전트는 자율적으로 도구(tools/)를 사용해 데이터 취득·판단·출력한다

### Screener 기동 시 추가 컨텍스트 (KIK-670)

Screener를 기동하기 전에 `tools/portfolio_io.py` 의 `load_portfolio()` 로 보유 종목 리스트를 취득해 prompt 에 포함시킨다.

```
# Screener의 prompt에 전달하는 정보
1. agent.md + examples.yaml 내용
2. 사용자 입력
3. 이전 에이전트의 결과 (연쇄 시: 투자 테제·맥락·제외 이유 포함)
4. 기보유 종목 리스트 (아래 종목은 결과에서 제외할 것)
```

보유 종목 리스트 취득이 실패한 경우(CSV 없음 등)엔 제외 없이 계속한다.

### 연쇄 vs 병렬 판단 기준 (KIK-672)

#### 에이전트 간 병렬 판단

`agents: [A, B]` 는 원칙적으로 **순서 있는 연쇄** 이고, A의 결과를 B의 prompt에 전달한다.

| 패턴 | 판단 | 예 |
|:---|:---|:---|
| A의 출력이 B의 입력에 영향을 줌 | **연쇄** | researcher → screener (테마 특정→테마별 스크리닝) |
| A와 B가 독립된 관점에서 같은 대상을 조사 | **병렬** | health-checker + researcher (정량+정성으로 시황 체크) |

병렬 기동해도 되는 경우는 routing.yaml에 명시적으로 독립이라고 판단할 수 있을 때만. 헷갈리면 연쇄를 택한다.

#### 오케스트레이터 주도 병렬화 (KIK-673)

**서브 에이전트에게 병렬을 지시해도 순차 실행된다.** 오케스트레이터 자신이 여러 Agent 도구를 하나의 메시지에서 동시 발행해 강제 병렬화한다.

##### Screener 의 병렬화

테마×지역 조합마다 독립된 Screener 서브 에이전트를 기동한다:

```
# NG: 하나의 Screener에 전체 테마를 맡김 (순차 실행됨)
Agent(screener, prompt="4 테마 전부")

# OK: 테마별로 독립된 Screener를 동시 발행 (병렬 실행됨)
Agent(screener-ai-jp, prompt="AI 테마 일본 주식")     ─┐
Agent(screener-defense, prompt="방위 테마 미국 주식")  ─┤ 동시 발행
Agent(screener-ev, prompt="EV 테마 일본 주식")        ─┘
→ 전체 결과를 받은 뒤 오케스트레이터가 머지·랭킹
```

##### Reviewer 의 병렬화

3명의 리뷰어를 독립된 서브 에이전트로 기동한다:

```
# NG: 하나의 Reviewer에 3개 LLM 전부를 맡김 (순차 실행됨)
Agent(reviewer, prompt="GPT/Gemini/Claude 전부")

# OK: 리뷰어별로 독립된 서브 에이전트를 동시 발행
Agent(risk-reviewer, prompt="GPT로 리스크 리뷰: call_llm('gpt', ...)")   ─┐
Agent(logic-reviewer, prompt="Gemini로 로직 리뷰: call_llm('gemini', ...)") ─┤ 동시 발행
데이터 리뷰: 오케스트레이터 자신이 실행 (Claude = 본인)           ─┘
→ 전체 결과를 받은 뒤 오케스트레이터가 통합 판단 (PASS/WARN/FAIL)
```

##### 단일 테마·단일 리뷰의 경우

테마가 하나뿐이거나 리뷰가 가벼운 경우엔 기존처럼 하나의 서브 에이전트에 맡겨도 된다. 병렬화는 여러 개의 독립 태스크가 있는 경우에만 적용한다.

### Reviewer 자동 삽입 (KIK-659)

에이전트 실행 후, `orchestration.yaml` 의 `auto_review` 규칙에 따라 Reviewer 필요 여부를 **자동 판정** 한다.
판정은 시스템으로 강제되므로 오케스트레이터가 의식적으로 판단할 필요는 없다.

**트리거 조건** (어느 하나라도 해당 → Reviewer 자동 기동):
1. 실행 에이전트에 `strategist` 가 포함됨
2. 실행 에이전트에 `screener` 가 포함됨 (스크리닝 결과도 투자 판단의 입구)
3. routing.yaml 의 해당 패턴에 `review: true` 플래그가 있음
4. 출력에 투자 판단 키워드(매도/매수/교체/리밸런싱 등)가 포함됨

**중복 실행 방지**: 동일 세션에서 이미 Reviewer가 실행되었다면 스킵한다.

### Reviewer 기동 시 lesson 주입

Reviewer 를 기동하기 전에 `tools/notes.py` 의 `load_notes(note_type="lesson")` 으로 로컬의 lesson을 취득하여 prompt 에 포함시킨다.
get_context() 가 Neo4j 미접속으로 None 을 반환해도, lesson 은 data/notes/ 에서 직접 읽을 수 있어 확실하게 리뷰에 반영된다.

```
# Reviewer 의 prompt 에 전달하는 정보
1. agent.md + examples.yaml 내용
2. 리뷰 대상 (이전 에이전트의 출력 전문)
3. 사용자 입력 (원래 의도)
4. 과거 lesson 목록 (load_notes(note_type="lesson") 로 취득)
```

## Direct Actions (기록 계열 작업)

routing.yaml 에서 `action: direct` 로 분류된 작업은 에이전트 불필요. 오케스트레이터가 직접 실행한다.

### 쓰기

| 작업 | 도구 | 데이터 저장 위치 |
|:---|:---|:---|
| 투자 메모 저장 (thesis/concern/lesson/observation/review/target/journal) | `tools/graphrag.py` merge_note | CSV(master) + Neo4j(view) |
| 워치리스트 추가·삭제 | CSV 직접 읽기·쓰기 | CSV(master) + Neo4j(view) |
| 매매 기록 (buy/sell) | `tools/graphrag.py` merge_trade | CSV(master) + Neo4j(view) |

판단이 필요 없는 데이터 조작이므로 에이전트는 기동하지 않는다.

### 읽기 (각 에이전트가 GraphRAG 경유로 취득)

| 데이터 | 읽는 에이전트 | 활용 방법 |
|:---|:---|:---|
| 투자 메모 | Analyst, Strategist | 과거 분석·테제와 비교 |
| lesson | Strategist, Reviewer | 판단 전 제약 조건, 편향 보정 |
| 워치리스트 | Screener | 후보와 중복 체크 |
| 매매 기록 | Health Checker, Analyst | PF 진단, 보유자 관점 분석 |

### 데이터 동기화 (KIK-676/677)

"sync 해줘", "데이터 동기화해", "정합성 체크" 로 로컬 → GraphRAG 의 차분 검출·동기화를 실행한다.

**동기화 플로우**:
1. `data/sync_status.yaml` 의 last_sync 를 확인
2. last_sync 보다 새로운 파일을 차분으로 검출
3. 차분 테이블을 사용자에게 제시
4. 사용자 확인 후, 로컬 → GraphRAG 방향으로 동기 실행
5. `data/sync_status.yaml` 갱신

**동기 대상**:

| data/ | GraphRAG 노드 | 동기 함수 |
|:---|:---|:---|
| data/notes/*.json | Note | merge_note() |
| data/history/screen/*.json | Screen + SURFACED | merge_screen() |
| data/history/trade/*.json | Trade + BOUGHT/SOLD | merge_trade() |
| data/history/report/*.json | Report + ANALYZED | merge_report() |
| data/history/research/*.json | Research | merge_note() |
| data/history/health/*.json | HealthCheck | merge_note() |
| data/portfolio.csv | Portfolio + HOLDS | sync_portfolio() |

**동기 방향은 항상 로컬 → GraphRAG** (단방향).
**중복 방지**: graph_store 의 모든 함수가 MERGE 를 사용. 동일 id 는 덮어쓰기되어 중복 등록되지 않는다.

**벡터 임베딩 생성**: sync 시 TEI (`src/data/embedding_client.py`) 가 사용 가능하면, 각 데이터의 semantic_summary 로부터 벡터 임베딩을 생성해 GraphRAG 노드에 부여한다. 이로써 "이전에 찾아본 반도체 관련" 같은 모호한 벡터 검색이 가능해진다. TEI 미기동 시엔 임베딩 없이 동기화한다 (graceful degradation).

### 데이터 저장 원칙

- 마스터: data/ (JSON/CSV) — **항상 저장. GraphRAG 유무와 무관**
- 뷰: GraphRAG / Neo4j (dual-write, 접속 시에만)
- GraphRAG 없이도 동작한다 (graceful degradation)

## Orchestration (자율 수정 루프)

`orchestration.yaml` 에 따라 에이전트 실행 후의 자동 재시도·에스컬레이션을 제어한다.

- 스크리닝 0건 → 조건을 완화해 자율 재시도 (최대 2회)
- Reviewer PASS/WARN → 그대로 출력 (자율)
- **Reviewer FAIL → FAIL 이유와 수정 방침안을 사용자에게 제시 → 승인 후 재시도** (최대 2회)
- 재시도 상한 도달 → 현 시점 결과를 그대로 제시

## Post-Action

### 1. 결과를 사용자에게 제시

에이전트의 출력을 사용자에게 제시한다. Reviewer의 자동 삽입은 `orchestration.yaml` 의 `auto_review` 로 제어.

### 2. 데이터 저장 (자율 실행) (KIK-674)

에이전트 실행 후, 결과를 아래에 저장한다. **사용자 지시를 기다리지 않고 자율적으로 실행한다.**

| 에이전트 | data/ 로컬 저장 |
|:---|:---|
| Screener | data/screening_results/{preset}_{date}.json |
| Analyst | data/reports/{symbol}_{date}.json |
| Researcher | data/research/{topic}_{date}.json |
| Health Checker | data/session_logs/{date}.json |
| Strategist | data/session_logs/{date}.json |
| Reviewer | data/reviews/{date}.json |

**데이터 저장 원칙**:
- **data/ (JSON/CSV) 는 항상 저장한다.** 이것이 유일한 자동 저장처
- **GraphRAG 로의 쓰기는 자동 실행하지 않는다.** 사용자가 "sync 해줘" 라고 지시한 경우에만 실행한다
- **저장의 최종 책임은 오케스트레이터가 진다.** 서브 에이전트가 "저장 완료"라고 보고해도 오케스트레이터는 반드시 직접 파일 존재를 확인(ls or read)하고, 없으면 자신이 저장한다. 서브 에이전트의 보고를 그대로 믿지 않는다 (저장 처리가 실패했을 가능성이 있음)

**저장 상태 표시**:

데이터 저장 후, 아래 상태를 사용자에게 반드시 표시한다:

```
💾 data/screening_results/trending_us_20260420.json
```

**sync 제안 (Neo4j 접속 시에만)**:

데이터 저장 후, Neo4j 가 접속 중이면 "sync 할까요?" 라고 사용자에게 확인한다.
Neo4j 미접속 시엔 제안하지 않는다 (graceful degradation).

```python
# Neo4j 접속 판정
from src.data.graph_store import is_connected
if is_connected():
    # → "💾 저장했습니다. sync 할까요?" 라고 제안
```

사용자가 승인한 경우에만 아래 "3. 데이터 동기화" 를 실행한다.

### 3. 데이터 동기화 (sync)

사용자가 "sync 해줘", "GraphRAG 와 동기화" 라고 지시했거나, 위 sync 제안을 사용자가 승인한 경우, data/ → GraphRAG 의 단방향 동기를 실행한다.

**sync 대상**:

| data/ | GraphRAG 노드 | 동기 함수 |
|:---|:---|:---|
| data/notes/*.json | Note | merge_note() |
| data/history/screen/*.json | Screen + SURFACED | merge_screen() |
| data/history/trade/*.json | Trade + BOUGHT/SOLD | merge_trade() |
| data/history/report/*.json | Report + ANALYZED | merge_report() |
| data/history/research/*.json | Research | merge_note() |
| data/history/health/*.json | HealthCheck | merge_note() |
| data/portfolio.csv | Portfolio + HOLDS | sync_portfolio() |

**sync 상태 관리**: `data/sync_status.yaml` 로 최종 동기 일시와 동기 완료 파일 목록을 관리. 파일의 갱신 일시가 last_sync 보다 새로우면 미동기로 판정.

**중복 방지**: graph_store 의 모든 함수가 Neo4j 의 MERGE 를 사용. 동일 id 의 데이터는 덮어쓰기되므로 초기 full sync 에서도 중복 등록되지 않는다.

### 4. 학습 기록 제안

에이전트 실행 후, 결과에 배움·교훈·깨달음이 있다고 판단되면 사용자에게 "기록할까요?" 라고 제안한다.

**제안 조건** (어느 하나라도 해당):
- Reviewer가 WARN/FAIL 을 냄 (실패 패턴의 기록 가치 있음)
- 과거 lesson 과 모순되는 결과가 나옴
- 사용자가 의외의 반응을 보임 (예상 밖 판단·확신)
- 스크리닝에서 새로운 테마·관점이 나옴

**제안 포맷**:
```
📝 배움을 기록할까요?
예: "방위주는 지정학 이벤트에서 반드시 오르는 것은 아니다"
```

**저장 플로우**:
1. 사용자 승인 → `tools/notes.py` 의 `save_note(note_type="lesson")` 으로 `data/notes/` 에 저장
2. Neo4j 접속 중 → 저장 후 바로 GraphRAG 에도 sync (`merge_note()`)
3. Neo4j 미접속 → data/ 에만 저장 (다음 sync 때 반영)

**기록하지 않는 경우**: 사용자가 불필요하다고 판단하면 스킵. 강제하지 않는다.

### 5. 다음 액션 제안

- 다음의 자연스러운 액션을 1~2개 제안한다
- 직전 대화에서 다룬 종목·결과를 이어받아, 생략된 정보를 보완한다

## References

- 라우팅 few-shot: [routing.yaml](./routing.yaml)
- 자율 수정 루프: [orchestration.yaml](./orchestration.yaml)
