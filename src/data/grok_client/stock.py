"""Stock-related Grok API functions: search_stock_deep, search_x_sentiment.

Extracted from grok_client.py during KIK-508 submodule split.
"""

from src.data.grok_client._common import (
    EMPTY_STOCK_DEEP,
    _call_grok_api,
    _is_japanese_stock,
    _parse_json_response,
)


# ---------------------------------------------------------------------------
# Prompt builders
# ---------------------------------------------------------------------------

def _build_sentiment_prompt(symbol: str, company_name: str = "", context: str = "") -> str:
    """Build the prompt for sentiment analysis."""
    name_part = f" ({company_name})" if company_name else ""
    context_block = f"{context}\n\n" if context else ""
    return (
        f"{context_block}"
        f"Search X for recent posts about {symbol}{name_part} stock. "
        f"Analyze the sentiment of the posts and provide:\n"
        f"1. A list of positive factors (bullish signals) mentioned\n"
        f"2. A list of negative factors (bearish signals) mentioned\n"
        f"3. An overall sentiment score from -1.0 (very bearish) to 1.0 (very bullish)\n\n"
        f"Respond in JSON format:\n"
        f'{{"positive": ["factor1", "factor2"], '
        f'"negative": ["factor1", "factor2"], '
        f'"sentiment_score": 0.0}}'
    )


def _build_stock_deep_prompt(symbol: str, company_name: str = "", context: str = "") -> str:
    """Build the prompt for deep stock research."""
    name_part = f" ({company_name})" if company_name else ""
    context_block = f"{context}\n\n" if context else ""
    if _is_japanese_stock(symbol):
        return (
            f"{context_block}"
            f"{symbol}{name_part} 에 대해 X(Twitter)와 Web의 최신 정보를 바탕으로 아래를 조사해 주세요.\n\n"
            f"1. 최근 중요 뉴스 (최근 1~2주)\n"
            f"2. 실적에 영향을 미치는 재료 (긍정/부정)\n"
            f"3. 기관투자가·애널리스트의 견해\n"
            f"4. X 상의 투자자 센티먼트\n"
            f"5. 경쟁사 비교에서의 주목점\n\n"
            f"JSON 형식으로 답변:\n"
            f'{{\n'
            f'  "recent_news": ["뉴스1", "뉴스2"],\n'
            f'  "catalysts": {{\n'
            f'    "positive": ["재료1", "재료2"],\n'
            f'    "negative": ["재료1", "재료2"]\n'
            f'  }},\n'
            f'  "analyst_views": ["견해1", "견해2"],\n'
            f'  "x_sentiment": {{\n'
            f'    "score": 0.0,\n'
            f'    "summary": "개요 텍스트",\n'
            f'    "key_opinions": ["의견1", "의견2"]\n'
            f'  }},\n'
            f'  "competitive_notes": ["주목점1", "주목점2"]\n'
            f'}}'
        )
    return (
        f"{context_block}"
        f"Research {symbol}{name_part} using X (Twitter) and web sources. Provide:\n\n"
        f"1. Key recent news (last 1-2 weeks)\n"
        f"2. Catalysts affecting earnings (positive/negative)\n"
        f"3. Institutional/analyst perspectives\n"
        f"4. X investor sentiment\n"
        f"5. Notable competitive dynamics\n\n"
        f"Respond in JSON:\n"
        f'{{\n'
        f'  "recent_news": ["news1", "news2"],\n'
        f'  "catalysts": {{\n'
        f'    "positive": ["catalyst1", "catalyst2"],\n'
        f'    "negative": ["catalyst1", "catalyst2"]\n'
        f'  }},\n'
        f'  "analyst_views": ["view1", "view2"],\n'
        f'  "x_sentiment": {{\n'
        f'    "score": 0.0,\n'
        f'    "summary": "summary text",\n'
        f'    "key_opinions": ["opinion1", "opinion2"]\n'
        f'  }},\n'
        f'  "competitive_notes": ["note1", "note2"]\n'
        f'}}'
    )


# ---------------------------------------------------------------------------
# Public search functions
# ---------------------------------------------------------------------------

def search_x_sentiment(
    symbol: str,
    company_name: str = "",
    timeout: int = 30,
    context: str = "",
) -> dict:
    """Search X for stock sentiment using Grok API.

    Parameters
    ----------
    symbol : str
        Stock ticker symbol (e.g. "AAPL", "7203.T").
    company_name : str
        Company name for better search context.
    timeout : int
        Request timeout in seconds.

    Returns
    -------
    dict
        Keys: positive (list[str]), negative (list[str]),
              sentiment_score (float, -1 to 1),
              raw_response (str).
        Returns empty result on error or when API is unavailable.
    """
    empty_result = {
        "positive": [],
        "negative": [],
        "sentiment_score": 0.0,
        "raw_response": "",
    }

    raw_text = _call_grok_api(_build_sentiment_prompt(symbol, company_name, context=context), timeout)
    if not raw_text:
        return empty_result

    result = dict(empty_result)
    result["raw_response"] = raw_text

    parsed = _parse_json_response(raw_text)
    if isinstance(parsed.get("positive"), list):
        result["positive"] = parsed["positive"]
    if isinstance(parsed.get("negative"), list):
        result["negative"] = parsed["negative"]
    score = parsed.get("sentiment_score")
    if isinstance(score, (int, float)):
        result["sentiment_score"] = max(-1.0, min(1.0, float(score)))

    return result


def search_stock_deep(
    symbol: str,
    company_name: str = "",
    timeout: int = 30,
    context: str = "",
) -> dict:
    """Deep research on a stock via X and web search.

    Parameters
    ----------
    symbol : str
        Ticker symbol (e.g. "7203.T", "AAPL").
    company_name : str
        Company name for prompt accuracy.
    timeout : int
        Request timeout in seconds.

    Returns
    -------
    dict
        See EMPTY_STOCK_DEEP for the schema.
    """
    raw_text = _call_grok_api(_build_stock_deep_prompt(symbol, company_name, context=context), timeout)
    if not raw_text:
        return dict(EMPTY_STOCK_DEEP)

    result = dict(EMPTY_STOCK_DEEP)
    result["raw_response"] = raw_text

    parsed = _parse_json_response(raw_text)
    if not parsed:
        return result

    if isinstance(parsed.get("recent_news"), list):
        result["recent_news"] = parsed["recent_news"]

    catalysts = parsed.get("catalysts")
    if isinstance(catalysts, dict):
        result["catalysts"] = {
            "positive": catalysts.get("positive", []) if isinstance(catalysts.get("positive"), list) else [],
            "negative": catalysts.get("negative", []) if isinstance(catalysts.get("negative"), list) else [],
        }

    if isinstance(parsed.get("analyst_views"), list):
        result["analyst_views"] = parsed["analyst_views"]

    x_sent = parsed.get("x_sentiment")
    if isinstance(x_sent, dict):
        score = x_sent.get("score", 0.0)
        result["x_sentiment"] = {
            "score": max(-1.0, min(1.0, float(score))) if isinstance(score, (int, float)) else 0.0,
            "summary": x_sent.get("summary", "") if isinstance(x_sent.get("summary"), str) else "",
            "key_opinions": x_sent.get("key_opinions", []) if isinstance(x_sent.get("key_opinions"), list) else [],
        }

    if isinstance(parsed.get("competitive_notes"), list):
        result["competitive_notes"] = parsed["competitive_notes"]

    return result
