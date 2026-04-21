"""GraphRAG Tool — Neo4j 지식 그래프 파사드.

tools/ 계층은 저장·조회만 담당한다. 판단 로직은 포함하지 않는다.
src/data/graph_store/ 와 src/data/graph_query/ 의 순수 함수를 re-export 한다.
Neo4j 미접속 시에는 graceful degradation (각 함수가 빈 값을 반환).
"""

import sys
from pathlib import Path

# 프로젝트 루트를 sys.path 에 추가
_project_root = str(Path(__file__).resolve().parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

# --- 조회 계열 (graph_query) ---
try:
    from src.data.graph_query import (  # noqa: E402
        get_prior_report,
        get_screening_frequency,
        get_trade_context,
        get_report_trend,
        get_research_chain,
        get_stock_news_history,
        get_sentiment_trend,
        get_catalysts,
        get_current_holdings,
        get_holdings_notes,
        get_stress_test_history,
        get_forecast_history,
        get_recent_market_context,
        get_upcoming_events,
        get_theme_trends,
        get_communities,
        get_stock_community,
        get_community_lessons,
    )
    HAS_GRAPH_QUERY = True
except ImportError:
    HAS_GRAPH_QUERY = False

# --- 저장 계열 (graph_store) ---
try:
    from src.data.graph_store import (  # noqa: E402
        get_stock_history,
        merge_note,
        merge_trade,
        merge_report,
        merge_screen,
        get_open_action_items,
    )
    HAS_GRAPH_STORE = True
except ImportError:
    HAS_GRAPH_STORE = False

# --- 컨텍스트 (auto_context) ---
try:
    from src.data.context import get_context  # noqa: E402
    HAS_CONTEXT = True
except ImportError:
    HAS_CONTEXT = False

__all__ = [
    # 조회 계열
    "get_prior_report",
    "get_screening_frequency",
    "get_trade_context",
    "get_report_trend",
    "get_research_chain",
    "get_stock_news_history",
    "get_sentiment_trend",
    "get_catalysts",
    "get_current_holdings",
    "get_holdings_notes",
    "get_stress_test_history",
    "get_forecast_history",
    "get_recent_market_context",
    "get_upcoming_events",
    "get_theme_trends",
    "get_communities",
    "get_stock_community",
    "get_community_lessons",
    # 저장 계열
    "get_stock_history",
    "merge_note",
    "merge_trade",
    "merge_report",
    "merge_screen",
    "get_open_action_items",
    # 컨텍스트
    "get_context",
    # 플래그
    "HAS_GRAPH_QUERY",
    "HAS_GRAPH_STORE",
    "HAS_CONTEXT",
]
