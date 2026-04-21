"""통화 환산 유틸리티 (한국 환경 기본값).

portfolio.csv 는 다중 통화(JPY/USD/SGD/HKD/KRW 등)로 기록될 수 있다.
사용자 기준 통화(기본: KRW)로 통일 환산해 PF 가치·손익을 계산할 때 사용한다.

yfinance 의 FX 심볼을 경유해 환율을 조회한다.
- USD→KRW: KRW=X
- JPY→KRW: KRWJPY=X  (또는 JPYKRW=X. yfinance 는 BASE+QUOTE=X 형식)

환율 조회 실패 시 None 반환. 호출측은 graceful degradation 한다.
"""

from __future__ import annotations

import time
from typing import Optional


# 기본 기준 통화 (한국 투자자)
DEFAULT_BASE_CURRENCY = "KRW"

# yfinance FX 심볼 매핑
# "QUOTE→BASE" 환율 = f"{QUOTE}{BASE}=X" (BASE 1단위 = QUOTE X 단위의 역수)
# 단 USD 가 BASE 일 때는 "KRW=X" 같은 약식 표기를 yfinance 가 허용함.

# 캐시: {(from, to): (rate, timestamp)}
_RATE_CACHE: dict[tuple[str, str], tuple[float, float]] = {}
_CACHE_TTL_SEC = 600  # 10분


def _fx_symbol(from_cur: str, to_cur: str) -> str:
    """yfinance 용 FX 심볼 생성 (헬퍼, 실제 조회는 ``_fetch_rate`` 가 담당).

    yfinance 환율 심볼 규약:
    - ``KRW=X`` = USD→KRW 환율 (1 USD 당 KRW 단위 수)
    - ``JPY=X`` = USD→JPY 환율
    - 즉 ``{QUOTE}=X`` 는 USD base 기준 QUOTE 표시 환율

    예: USD→KRW 는 ``KRW=X`` (직접).
    KRW→USD 는 동일 심볼 ``KRW=X`` 값의 역수.
    JPY→KRW 같은 크로스 환율은 USD 를 경유: ``(KRW=X) / (JPY=X)``.
    """
    from_cur = from_cur.upper()
    to_cur = to_cur.upper()
    if from_cur == to_cur:
        return ""
    if from_cur == "USD":
        return f"{to_cur}=X"
    if to_cur == "USD":
        # 반환값 의미: USD→FROM 환율. 실제 FROM→USD 계산 시 역수 필요.
        return f"{from_cur}=X"
    # 크로스 환율은 `_fetch_rate` 에서 USD 경유로 두 심볼을 따로 조회한다.
    # 이 헬퍼는 참조용으로 "TO" + "FROM" =X 조합을 반환하지만 실 사용처 없음.
    return f"{to_cur}{from_cur}=X"


def get_exchange_rate(from_cur: str, to_cur: str) -> Optional[float]:
    """환율 조회. ``from_cur`` 1단위 = 반환값 단위의 ``to_cur``.

    예: ``get_exchange_rate("USD", "KRW")`` → 1350 (1 USD = 1350 KRW).

    캐시 TTL 10분. yfinance 연결 실패 시 None.
    """
    from_cur = from_cur.upper()
    to_cur = to_cur.upper()
    if from_cur == to_cur:
        return 1.0

    # 캐시 확인
    key = (from_cur, to_cur)
    cached = _RATE_CACHE.get(key)
    if cached is not None:
        rate, ts = cached
        if time.time() - ts < _CACHE_TTL_SEC:
            return rate

    rate = _fetch_rate(from_cur, to_cur)
    if rate is not None:
        _RATE_CACHE[key] = (rate, time.time())
    return rate


def _fetch_rate(from_cur: str, to_cur: str) -> Optional[float]:
    """yfinance 로 실제 환율 조회. 실패 시 None."""
    try:
        import yfinance as yf
    except ImportError:
        return None

    # 직접 경로 (USD 가 한쪽인 경우)
    if from_cur == "USD":
        sym = f"{to_cur}=X"
        return _ticker_close(yf, sym)
    if to_cur == "USD":
        sym = f"{from_cur}=X"
        usd_to_from = _ticker_close(yf, sym)
        return (1.0 / usd_to_from) if usd_to_from and usd_to_from != 0 else None

    # 크로스 환율: from → USD → to
    usd_to_from = _ticker_close(yf, f"{from_cur}=X")
    usd_to_to = _ticker_close(yf, f"{to_cur}=X")
    if not usd_to_from or not usd_to_to or usd_to_from == 0:
        return None
    # from→USD = 1/usd_to_from, USD→to = usd_to_to
    return usd_to_to / usd_to_from


def _ticker_close(yf_module, symbol: str) -> Optional[float]:
    """yfinance 에서 심볼의 최신 종가 반환. 실패 시 None."""
    try:
        t = yf_module.Ticker(symbol)
        hist = t.history(period="5d")
        if hist is None or hist.empty or "Close" not in hist.columns:
            return None
        closes = hist["Close"].dropna()
        if len(closes) == 0:
            return None
        return float(closes.iloc[-1])
    except Exception:
        return None


def convert(amount: float, from_cur: str, to_cur: str = DEFAULT_BASE_CURRENCY) -> Optional[float]:
    """금액을 ``from_cur`` 에서 ``to_cur`` 로 환산.

    Returns
    -------
    float | None
        환산 결과. 환율 조회 실패 시 None.
    """
    if amount is None:
        return None
    rate = get_exchange_rate(from_cur, to_cur)
    if rate is None:
        return None
    return amount * rate


def portfolio_value_in_base(
    positions: list[dict],
    prices: dict[str, float],
    base: str = DEFAULT_BASE_CURRENCY,
) -> dict:
    """포트폴리오 전체 가치를 기준 통화로 환산.

    Parameters
    ----------
    positions : list[dict]
        ``load_portfolio()`` 의 출력. 각 dict 에 symbol, shares, cost_price, cost_currency 필요.
    prices : dict[str, float]
        {symbol: 현재가(종목 로컬 통화)}.
    base : str
        환산 기준 통화 (기본 KRW).

    Returns
    -------
    dict
        {
            "total_base": float | None,            # 기준 통화 환산 총가치
            "positions": [                         # 포지션별 상세
                {symbol, shares, price_local, currency, value_local, value_base, rate}
            ],
            "missing_rates": [str],                # 환율 미조회 통화
            "base_currency": str,
        }
    """
    rows: list[dict] = []
    missing: list[str] = []
    total_base: Optional[float] = 0.0

    for pos in positions:
        sym = pos.get("symbol", "")
        shares = pos.get("shares", 0)
        cur = (pos.get("cost_currency") or "").upper() or base
        price = prices.get(sym)
        if price is None:
            rows.append({
                "symbol": sym, "shares": shares, "currency": cur,
                "price_local": None, "value_local": None,
                "value_base": None, "rate": None,
            })
            total_base = None
            continue
        value_local = price * shares
        rate = get_exchange_rate(cur, base)
        if rate is None:
            if cur not in missing:
                missing.append(cur)
            value_base = None
            total_base = None
        else:
            value_base = value_local * rate
            if total_base is not None:
                total_base += value_base
        rows.append({
            "symbol": sym, "shares": shares, "currency": cur,
            "price_local": price, "value_local": value_local,
            "value_base": value_base, "rate": rate,
        })

    return {
        "total_base": total_base,
        "positions": rows,
        "missing_rates": missing,
        "base_currency": base,
    }
