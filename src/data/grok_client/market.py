"""Market-related Grok API functions: search_market, search_trending_stocks, get_trending_themes.

Extracted from grok_client.py during KIK-508 submodule split.
"""

from typing import Optional

from src.data.grok_client._common import (
    EMPTY_MARKET,
    EMPTY_TRENDING,
    EMPTY_TRENDING_THEMES,
    _call_grok_api,
    _parse_json_response,
    _parse_json_array_response,
)


# ---------------------------------------------------------------------------
# Prompt builders
# ---------------------------------------------------------------------------

def _build_trending_prompt(region: str = "japan", theme: Optional[str] = None) -> str:
    """Build the prompt for discovering trending stocks on X."""
    _REGION_DESC = {
        "japan": ("일본 주식", "Tokyo Stock Exchange", ".T"),
        "jp": ("일본 주식", "Tokyo Stock Exchange", ".T"),
        "us": ("미국 주식", "US stock exchanges (NYSE/NASDAQ)", ""),
        "asean": ("ASEAN주식", "Singapore/Thailand/Malaysia/Indonesia/Philippines exchanges",
                  ".SI/.BK/.KL/.JK/.PS"),
        "sg": ("싱가포르주식", "Singapore Exchange", ".SI"),
        "th": ("태국주식", "Stock Exchange of Thailand", ".BK"),
        "hk": ("홍콩주식", "Hong Kong Stock Exchange", ".HK"),
        "kr": ("한국주식", "Korea Exchange", ".KS"),
        "tw": ("대만주식", "Taiwan Stock Exchange", ".TW"),
    }
    label, exchange, suffix = _REGION_DESC.get(region, _REGION_DESC["japan"])

    theme_part = f"\nFocus specifically on the theme/sector: {theme}" if theme else ""

    if suffix:
        suffix_inst = (
            f"Use Yahoo Finance ticker format with suffix '{suffix}' "
            f"(e.g., 7203{suffix.split('/')[0]} for Toyota)."
        )
    else:
        suffix_inst = "Use standard Yahoo Finance ticker symbols (e.g., AAPL, MSFT)."

    if region in ("japan", "jp"):
        return (
            f"X(Twitter)에서 지금 투자자들 사이에서 화제가 되고 있는 {label}을 검색해 주세요."
            f"{theme_part}\n\n"
            f"실적 서프라이즈, 신제품 발표, 규제 변경, 업계 트렌드 등으로 주목받고 있는 "
            f"종목을 10~20개 찾아 주세요.\n"
            f"각 종목에 대해 티커 심볼과 화제가 된 이유를 제공해 주세요.\n\n"
            f"중요: {suffix_inst}\n"
            f"Yahoo Finance에서 검색 가능한 실존하는 티커만 반환해 주세요.\n\n"
            f"JSON 형식으로 답변:\n"
            f'{{\n'
            f'  "stocks": [\n'
            f'    {{"ticker": "심볼", "name": "기업명", "reason": "화제가 된 이유"}}\n'
            f'  ],\n'
            f'  "market_context": "X 상의 시장 센티먼트 개요"\n'
            f'}}'
        )
    return (
        f"Search X (Twitter) for stocks that are currently trending or heavily discussed "
        f"among investors in the {label} ({exchange}) market.{theme_part}\n\n"
        f"Find 10-20 stocks getting significant attention on X right now. "
        f"For each stock, provide the ticker symbol and a brief reason WHY it is trending.\n\n"
        f"IMPORTANT: {suffix_inst}\n"
        f"Return ONLY valid, real ticker symbols that can be looked up on Yahoo Finance.\n\n"
        f"Respond in JSON format:\n"
        f'{{\n'
        f'  "stocks": [\n'
        f'    {{"ticker": "SYMBOL", "name": "Company Name", "reason": "Why it is trending"}}\n'
        f'  ],\n'
        f'  "market_context": "Brief summary of the current market mood on X"\n'
        f'}}'
    )


def _build_market_prompt(market_or_index: str, context: str = "") -> str:
    """Build the prompt for market research."""
    context_block = f"{context}\n\n" if context else ""
    return (
        f"{context_block}"
        f"「{market_or_index}」의 최신 마켓 개황을 X(Twitter)와 Web의 정보를 바탕으로 조사해 주세요.\n\n"
        f"1. 최근 가격 움직임과 요인\n"
        f"2. 매크로 경제의 영향(금리·환율·상품)\n"
        f"3. 센티먼트(강세/약세 균형)\n"
        f"4. 주목 이벤트·경제 지표 예정\n"
        f"5. 섹터 로테이션의 징후\n\n"
        f"JSON 형식으로 답변:\n"
        f'{{\n'
        f'  "price_action": "최근 가격 움직임 요약",\n'
        f'  "macro_factors": ["요인1", "요인2"],\n'
        f'  "sentiment": {{\n'
        f'    "score": 0.0,\n'
        f'    "summary": "개요"\n'
        f'  }},\n'
        f'  "upcoming_events": ["이벤트1", "이벤트2"],\n'
        f'  "sector_rotation": ["징후1", "징후2"]\n'
        f'}}'
    )


def _build_trending_themes_prompt(region: str = "global") -> str:
    """Build prompt for discovering trending investment themes (KIK-440)."""
    region_desc = {"japan": "일본 시장", "jp": "일본 시장", "us": "미국 시장", "global": "글로벌 시장"}
    label = region_desc.get(region, f"{region.upper()} 시장")
    valid_keys = "ai, ev, cloud-saas, cybersecurity, biotech, renewable-energy, fintech, defense, healthcare"

    return (
        f"X(Twitter)와 Web의 정보를 바탕으로, 지금 {label}에서 투자자가 주목하는 "
        f"섹터·투자 테마를 조사해 주세요.\n\n"
        f"모멘텀이 있는 테마를 3~5개 특정하고, 각 테마에 대해:\n"
        f"- 왜 지금 주목받고 있는가(간결한 이유)\n"
        f"- 신뢰도(0.0~1.0)\n"
        f"를 제공해 주세요.\n\n"
        f"중요: theme 는 아래 키 중 하나로 반환해 주세요:\n"
        f"{valid_keys}\n\n"
        f"JSON 형식으로 답변:\n"
        f"[\n"
        f'  {{"theme": "테마키", "reason": "주목 이유(한국어)", "confidence": 0.85}}\n'
        f"]"
    )


# ---------------------------------------------------------------------------
# Public search functions
# ---------------------------------------------------------------------------

def search_market(
    market_or_index: str,
    timeout: int = 30,
    context: str = "",
) -> dict:
    """Research a market or index via X and web search.

    Parameters
    ----------
    market_or_index : str
        Market name or index (e.g. "닛케이 평균", "S&P500").
    timeout : int
        Request timeout in seconds.

    Returns
    -------
    dict
        See EMPTY_MARKET for the schema.
    """
    raw_text = _call_grok_api(_build_market_prompt(market_or_index, context=context), timeout)
    if not raw_text:
        return dict(EMPTY_MARKET)

    result = dict(EMPTY_MARKET)
    result["raw_response"] = raw_text

    parsed = _parse_json_response(raw_text)
    if not parsed:
        return result

    if isinstance(parsed.get("price_action"), str):
        result["price_action"] = parsed["price_action"]
    if isinstance(parsed.get("macro_factors"), list):
        result["macro_factors"] = parsed["macro_factors"]

    sentiment = parsed.get("sentiment")
    if isinstance(sentiment, dict):
        score = sentiment.get("score", 0.0)
        result["sentiment"] = {
            "score": max(-1.0, min(1.0, float(score))) if isinstance(score, (int, float)) else 0.0,
            "summary": sentiment.get("summary", "") if isinstance(sentiment.get("summary"), str) else "",
        }

    if isinstance(parsed.get("upcoming_events"), list):
        result["upcoming_events"] = parsed["upcoming_events"]
    if isinstance(parsed.get("sector_rotation"), list):
        result["sector_rotation"] = parsed["sector_rotation"]

    return result


def search_trending_stocks(
    region: str = "japan",
    theme: Optional[str] = None,
    timeout: int = 60,
) -> dict:
    """Search X for currently trending stocks in a specific market region.

    Parameters
    ----------
    region : str
        Market region (japan/us/asean/sg/hk/kr/tw).
    theme : str | None
        Optional theme/sector filter (AI/semiconductor/EV/etc).
    timeout : int
        Request timeout in seconds.

    Returns
    -------
    dict
        Keys: stocks (list of {ticker, name, reason}),
              market_context (str), raw_response (str).
    """
    raw_text = _call_grok_api(_build_trending_prompt(region, theme), timeout)
    if not raw_text:
        return dict(EMPTY_TRENDING)

    result = dict(EMPTY_TRENDING)
    result["raw_response"] = raw_text

    parsed = _parse_json_response(raw_text)
    if not parsed:
        return result

    stocks_raw = parsed.get("stocks")
    if isinstance(stocks_raw, list):
        validated = []
        for item in stocks_raw:
            if isinstance(item, dict) and isinstance(item.get("ticker"), str):
                validated.append({
                    "ticker": item["ticker"].strip(),
                    "name": item.get("name", "") if isinstance(item.get("name"), str) else "",
                    "reason": item.get("reason", "") if isinstance(item.get("reason"), str) else "",
                })
        result["stocks"] = validated

    if isinstance(parsed.get("market_context"), str):
        result["market_context"] = parsed["market_context"]

    return result


def get_trending_themes(
    region: str = "global",
    timeout: int = 30,
) -> dict:
    """Discover trending investment themes via Grok X/Web search (KIK-440).

    Parameters
    ----------
    region : str
        Market region for theme discovery (japan/us/global).
    timeout : int
        Request timeout in seconds.

    Returns
    -------
    dict
        Keys: themes (list of {theme, reason, confidence}),
              raw_response (str).
    """
    raw_text = _call_grok_api(_build_trending_themes_prompt(region), timeout)
    if not raw_text:
        return dict(EMPTY_TRENDING_THEMES)

    result = dict(EMPTY_TRENDING_THEMES)
    result["raw_response"] = raw_text

    # Try array first (expected format), then object with "themes" key
    parsed = _parse_json_array_response(raw_text)
    if not parsed:
        obj = _parse_json_response(raw_text)
        parsed = obj.get("themes", []) if isinstance(obj.get("themes"), list) else []

    validated = []
    for item in parsed:
        if isinstance(item, dict) and isinstance(item.get("theme"), str):
            validated.append({
                "theme": item["theme"].strip().lower(),
                "reason": item.get("reason", "") if isinstance(item.get("reason"), str) else "",
                "confidence": float(item.get("confidence", 0.5)) if isinstance(item.get("confidence"), (int, float)) else 0.5,
            })
    validated.sort(key=lambda x: x["confidence"], reverse=True)
    result["themes"] = validated
    return result
