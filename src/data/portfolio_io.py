"""Portfolio I/O: CSV load/save and position operations (KIK-578 split).

Extracted from portfolio_manager.py. Provides CSV-based portfolio
persistence with position tracking and P&L calculation.
"""

import csv
import os
from datetime import datetime
from typing import Optional

from src.data.ticker_utils import (
    SUFFIX_TO_CURRENCY as _SUFFIX_TO_CURRENCY,
    infer_currency as _infer_currency,
)

# CSV path (default)
DEFAULT_CSV_PATH = os.path.join(
    os.path.dirname(__file__),
    "..",
    "..",
    "data",
    "portfolio.csv",
)

# CSV column definitions
CSV_COLUMNS = [
    "symbol",
    "shares",
    "cost_price",
    "cost_currency",
    "purchase_date",
    "memo",
]


# ---------------------------------------------------------------------------
# CSV I/O
# ---------------------------------------------------------------------------


def load_portfolio(csv_path: str = DEFAULT_CSV_PATH) -> list[dict]:
    """CSV에서 포트폴리오를 읽어온다.

    Returns
    -------
    list[dict]
        각 행이 dict: {symbol, shares, cost_price, cost_currency, purchase_date, memo}
        shares는 int, cost_price는 float로 변환됨.
        파일이 존재하지 않으면 빈 리스트를 반환.
    """
    csv_path = os.path.normpath(csv_path)
    if not os.path.exists(csv_path):
        return []

    portfolio: list[dict] = []
    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            position = {
                "symbol": row.get("symbol", "").strip(),
                "shares": int(float(row.get("shares", 0))),
                "cost_price": float(row.get("cost_price", 0.0)),
                "cost_currency": row.get("cost_currency", "JPY").strip(),
                "purchase_date": row.get("purchase_date", "").strip(),
                "memo": row.get("memo", "").strip(),
            }
            if position["symbol"] and position["shares"] > 0:
                portfolio.append(position)

    return portfolio


def save_portfolio(
    portfolio: list[dict], csv_path: str = DEFAULT_CSV_PATH
) -> None:
    """포트폴리오를 CSV에 저장.

    디렉터리가 존재하지 않으면 자동 생성한다.
    """
    csv_path = os.path.normpath(csv_path)
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)

    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for pos in portfolio:
            writer.writerow(
                {
                    "symbol": pos.get("symbol", ""),
                    "shares": pos.get("shares", 0),
                    "cost_price": pos.get("cost_price", 0.0),
                    "cost_currency": pos.get("cost_currency", "JPY"),
                    "purchase_date": pos.get("purchase_date", ""),
                    "memo": pos.get("memo", ""),
                }
            )


# ---------------------------------------------------------------------------
# Position operations
# ---------------------------------------------------------------------------


def add_position(
    csv_path: str,
    symbol: str,
    shares: int,
    cost_price: float,
    cost_currency: str = "JPY",
    purchase_date: Optional[str] = None,
    memo: str = "",
) -> dict:
    """신규 포지션 추가 or 기존 포지션에 추가 매수.

    기존 종목이 있는 경우:
    - 주수를 가산
    - 평균 취득 단가를 재계산: new_avg = (old_shares * old_price + new_shares * new_price) / total_shares
    - purchase_date 는 최신 날짜로 갱신

    Returns
    -------
    dict
        갱신된 포지션 dict
    """
    if purchase_date is None:
        purchase_date = datetime.now().strftime("%Y-%m-%d")

    portfolio = load_portfolio(csv_path)

    # Search for existing position with same symbol
    existing = None
    for pos in portfolio:
        if pos["symbol"].upper() == symbol.upper():
            existing = pos
            break

    if existing is not None:
        # 기존 포지션에 추가 매수 → 평균 취득 단가를 재계산
        old_shares = existing["shares"]
        old_price = existing["cost_price"]
        total_shares = old_shares + shares
        if total_shares > 0:
            new_avg = (old_shares * old_price + shares * cost_price) / total_shares
        else:
            new_avg = cost_price

        existing["shares"] = total_shares
        existing["cost_price"] = round(new_avg, 4)
        existing["purchase_date"] = purchase_date
        if memo:
            existing["memo"] = memo
        result = dict(existing)
    else:
        # 신규 포지션
        new_pos = {
            "symbol": symbol.upper() if "." not in symbol else symbol,
            "shares": shares,
            "cost_price": cost_price,
            "cost_currency": cost_currency,
            "purchase_date": purchase_date,
            "memo": memo,
        }
        portfolio.append(new_pos)
        result = dict(new_pos)

    save_portfolio(portfolio, csv_path)
    return result


def sell_position(
    csv_path: str,
    symbol: str,
    shares: int,
    sell_price: Optional[float] = None,
    sell_date: Optional[str] = None,
) -> dict:
    """매도. shares 만큼 차감. 0 이하가 되면 행을 삭제.

    Parameters
    ----------
    sell_price : float, optional
        매도 단가. 지정 시 realized_pnl / pnl_rate 계산.
    sell_date : str, optional
        매도일 (YYYY-MM-DD). 지정 시 hold_days 계산.

    Returns
    -------
    dict
        갱신된 포지션 dict (삭제된 경우엔 shares=0 의 dict).
        KIK-441: sold_shares / sell_price / realized_pnl / pnl_rate / hold_days 추가.

    Raises
    ------
    ValueError
        종목이 없는 경우 또는 보유 수를 초과하는 매도의 경우
    """
    portfolio = load_portfolio(csv_path)

    target_idx = None
    for i, pos in enumerate(portfolio):
        if pos["symbol"].upper() == symbol.upper():
            target_idx = i
            break

    if target_idx is None:
        raise ValueError(f"종목 {symbol} 은(는) 포트폴리오에 존재하지 않습니다.")

    target = portfolio[target_idx]

    if shares > target["shares"]:
        raise ValueError(
            f"종목 {symbol} 의 보유 수 ({target['shares']}) 를 초과하는 "
            f"매도 수 ({shares}) 가 지정되었습니다."
        )

    remaining = target["shares"] - shares

    if remaining <= 0:
        # 포지션 전량 매도 → 행을 삭제
        result = dict(target)
        result["shares"] = 0
        portfolio.pop(target_idx)
    else:
        target["shares"] = remaining
        result = dict(target)

    save_portfolio(portfolio, csv_path)

    # KIK-441: P&L 필드 추가
    result["sold_shares"] = shares
    result["sell_price"] = sell_price

    cost_price = target.get("cost_price")
    if sell_price is not None and cost_price is not None and cost_price != 0:
        result["realized_pnl"] = (sell_price - cost_price) * shares
        result["pnl_rate"] = (sell_price - cost_price) / cost_price
    else:
        result["realized_pnl"] = None
        result["pnl_rate"] = None

    purchase_date = target.get("purchase_date", "")
    if sell_date and purchase_date:
        try:
            from datetime import date as _date
            d1 = _date.fromisoformat(purchase_date)
            d2 = _date.fromisoformat(sell_date)
            result["hold_days"] = (d2 - d1).days
        except (ValueError, TypeError):
            result["hold_days"] = None
    else:
        result["hold_days"] = None

    return result


def get_performance_review(
    year: Optional[int] = None,
    symbol: Optional[str] = None,
    base_dir: str = "data/history",
) -> dict:
    """매매 퍼포먼스 리뷰 집계 (KIK-441).

    data/history/trade/*.json 에서 trade_type="sell" 이고
    realized_pnl 이 있는 레코드를 집계해 통계를 반환한다.

    Parameters
    ----------
    year : int, optional
        지정 연도로 필터 (예: 2026). None 이면 전 기간.
    symbol : str, optional
        지정 심볼로 필터. None 이면 전 종목.
    base_dir : str
        history 루트 디렉터리.

    Returns
    -------
    dict
        {
            "trades": [...],  # 필터된 sell 레코드 일람
            "stats": {
                "total": int,
                "wins": int,
                "win_rate": float | None,
                "avg_return": float | None,   # pnl_rate 의 평균
                "avg_hold_days": float | None,
                "total_pnl": float | None,
            }
        }
    """
    from src.data.history import load_history

    all_trades = load_history("trade", base_dir=base_dir)

    # sell 이고 realized_pnl 이 있는 것만
    sells = [
        t for t in all_trades
        if t.get("trade_type") == "sell" and t.get("realized_pnl") is not None
    ]

    # year 필터
    if year is not None:
        sells = [t for t in sells if str(t.get("date", "")).startswith(str(year))]

    # symbol 필터
    if symbol is not None:
        sym_upper = symbol.upper()
        sells = [t for t in sells if t.get("symbol", "").upper() == sym_upper]

    # 통계 계산
    total = len(sells)
    if total == 0:
        return {
            "trades": [],
            "stats": {
                "total": 0,
                "wins": 0,
                "win_rate": None,
                "avg_return": None,
                "avg_hold_days": None,
                "total_pnl": None,
            },
        }

    wins = sum(1 for t in sells if (t.get("realized_pnl") or 0) > 0)
    win_rate = wins / total

    pnl_rates_stored = [t["pnl_rate"] for t in sells if t.get("pnl_rate") is not None]
    avg_return = sum(pnl_rates_stored) / len(pnl_rates_stored) if pnl_rates_stored else None

    hold_days_list = [t["hold_days"] for t in sells if t.get("hold_days") is not None]
    avg_hold_days = sum(hold_days_list) / len(hold_days_list) if hold_days_list else None

    total_pnl = sum(t.get("realized_pnl", 0) or 0 for t in sells)

    return {
        "trades": sells,
        "stats": {
            "total": total,
            "wins": wins,
            "win_rate": win_rate,
            "avg_return": avg_return,
            "avg_hold_days": avg_hold_days,
            "total_pnl": total_pnl,
        },
    }
