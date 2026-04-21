"""Grok API Tool — Grok (xAI) 검색 파사드.

tools/ 계층은 API 호출만 담당한다. 판단 로직은 포함하지 않는다.
src/data/grok_client/ 의 순수 검색 함수들을 re-export 한다.
XAI_API_KEY 미설정 시에는 graceful degradation (각 함수가 빈 값을 반환).
"""

import sys
from pathlib import Path

# 프로젝트 루트를 sys.path 에 추가
_project_root = str(Path(__file__).resolve().parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

try:
    from src.data.grok_client import (  # noqa: E402
        # 가용성 체크
        is_available,
        get_error_status,
        # 종목 검색
        search_stock_deep,
        search_x_sentiment,
        # 마켓 검색
        search_market,
        search_trending_stocks,
        get_trending_themes,
        # 업종 검색
        search_industry,
        # 비즈니스 모델 검색
        search_business,
        # 텍스트 합성
        synthesize_text,
    )
    HAS_GROK = True
except ImportError:
    HAS_GROK = False

__all__ = [
    # 가용성
    "is_available",
    "get_error_status",
    # 종목
    "search_stock_deep",
    "search_x_sentiment",
    # 마켓
    "search_market",
    "search_trending_stocks",
    "get_trending_themes",
    # 업종
    "search_industry",
    # 비즈니스 모델
    "search_business",
    # 텍스트 합성
    "synthesize_text",
    # 플래그
    "HAS_GROK",
]
