"""통화 환산 도구 파사드. ``src/data/currency.py`` 의 얇은 래퍼.

에이전트는 본 도구로 환율·PF 기준 통화 환산을 수행한다.
"""

try:
    from src.data.currency import (
        DEFAULT_BASE_CURRENCY,
        convert,
        get_exchange_rate,
        portfolio_value_in_base,
    )
    HAS_CURRENCY = True
except ImportError:
    HAS_CURRENCY = False
    DEFAULT_BASE_CURRENCY = "KRW"

    def get_exchange_rate(*args, **kwargs):  # type: ignore[misc]
        return None

    def convert(*args, **kwargs):  # type: ignore[misc]
        return None

    def portfolio_value_in_base(*args, **kwargs):  # type: ignore[misc]
        return {"total_base": None, "positions": [], "missing_rates": [], "base_currency": DEFAULT_BASE_CURRENCY}


__all__ = [
    "HAS_CURRENCY",
    "DEFAULT_BASE_CURRENCY",
    "convert",
    "get_exchange_rate",
    "portfolio_value_in_base",
]
