"""Tests for src/data/currency.py (통화 환산 유틸리티)."""

from unittest.mock import patch

import pytest

from src.data.currency import (
    DEFAULT_BASE_CURRENCY,
    convert,
    get_exchange_rate,
    portfolio_value_in_base,
)


@pytest.fixture(autouse=True)
def _clear_currency_cache():
    """테스트 간 캐시 격리. 전역 _RATE_CACHE 오염 방지."""
    from src.data import currency as cur_mod
    cur_mod._RATE_CACHE.clear()
    yield
    cur_mod._RATE_CACHE.clear()


class TestDefaultBase:
    def test_default_is_krw(self):
        """기본 기준 통화는 KRW (한국 환경)."""
        assert DEFAULT_BASE_CURRENCY == "KRW"


class TestGetExchangeRate:
    def test_same_currency_returns_one(self):
        """동일 통화면 1.0."""
        assert get_exchange_rate("KRW", "KRW") == 1.0
        assert get_exchange_rate("USD", "USD") == 1.0

    def test_fetch_failure_returns_none(self):
        """환율 조회 실패 시 None."""
        with patch("src.data.currency._fetch_rate", return_value=None):
            # 캐시 우회를 위해 새로운 통화쌍 사용
            assert get_exchange_rate("XXX", "YYY") is None

    def test_cached_rate_reused(self):
        """캐시 TTL 내 재조회는 _fetch_rate 호출 안 함."""
        from src.data import currency as cur_mod
        # 캐시 직접 주입
        cur_mod._RATE_CACHE[("AAA", "BBB")] = (1234.5, __import__("time").time())
        with patch("src.data.currency._fetch_rate") as mock_fetch:
            result = get_exchange_rate("AAA", "BBB")
        assert result == 1234.5
        mock_fetch.assert_not_called()


class TestConvert:
    def test_none_amount_returns_none(self):
        assert convert(None, "USD", "KRW") is None

    def test_same_currency_unchanged(self):
        assert convert(1000.0, "KRW", "KRW") == 1000.0

    def test_applies_rate(self):
        with patch("src.data.currency.get_exchange_rate", return_value=1350.0):
            assert convert(100.0, "USD", "KRW") == 135000.0

    def test_rate_unavailable_returns_none(self):
        with patch("src.data.currency.get_exchange_rate", return_value=None):
            assert convert(100.0, "USD", "KRW") is None


class TestPortfolioValueInBase:
    def test_all_krw_positions(self):
        positions = [
            {"symbol": "005930.KS", "shares": 10, "cost_currency": "KRW"},
        ]
        prices = {"005930.KS": 70000}
        with patch("src.data.currency.get_exchange_rate", return_value=1.0):
            result = portfolio_value_in_base(positions, prices, base="KRW")
        assert result["total_base"] == 700000
        assert result["positions"][0]["value_base"] == 700000
        assert result["missing_rates"] == []

    def test_mixed_currency(self):
        positions = [
            {"symbol": "005930.KS", "shares": 10, "cost_currency": "KRW"},
            {"symbol": "AAPL", "shares": 5, "cost_currency": "USD"},
        ]
        prices = {"005930.KS": 70000, "AAPL": 200}

        def fake_rate(from_cur, to_cur):
            if from_cur == "KRW" and to_cur == "KRW":
                return 1.0
            if from_cur == "USD" and to_cur == "KRW":
                return 1350.0
            return None

        with patch("src.data.currency.get_exchange_rate", side_effect=fake_rate):
            result = portfolio_value_in_base(positions, prices, base="KRW")
        # 70000*10 + 200*5*1350 = 700000 + 1350000 = 2050000
        assert result["total_base"] == 2050000
        assert result["missing_rates"] == []

    def test_missing_price(self):
        positions = [{"symbol": "UNK", "shares": 10, "cost_currency": "KRW"}]
        prices = {}
        result = portfolio_value_in_base(positions, prices)
        assert result["total_base"] is None
        assert result["positions"][0]["value_local"] is None

    def test_missing_rate(self):
        positions = [{"symbol": "X.TW", "shares": 100, "cost_currency": "TWD"}]
        prices = {"X.TW": 500}
        with patch("src.data.currency.get_exchange_rate", return_value=None):
            result = portfolio_value_in_base(positions, prices, base="KRW")
        assert result["total_base"] is None
        assert "TWD" in result["missing_rates"]
