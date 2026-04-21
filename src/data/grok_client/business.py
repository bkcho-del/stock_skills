"""Business model analysis Grok API functions: search_business, synthesize_text.

Extracted from grok_client.py during KIK-508 submodule split.
"""

from src.data.grok_client._common import (
    EMPTY_BUSINESS,
    _call_grok_api,
    _get_api_key,
    _is_japanese_stock,
    _contains_japanese,
    _parse_json_response,
    reset_error_state,
)


# ---------------------------------------------------------------------------
# Prompt builders
# ---------------------------------------------------------------------------

def _build_business_prompt(symbol: str, company_name: str = "", context: str = "") -> str:
    """Build the prompt for business model analysis."""
    name_part = f" ({company_name})" if company_name else ""
    context_block = f"{context}\n\n" if context else ""
    if _is_japanese_stock(symbol) or _contains_japanese(company_name):
        return (
            f"{context_block}"
            f"{symbol}{name_part} 의 비즈니스 모델에 대해, Web과 X(Twitter)의 정보를 바탕으로 자세히 분석해 주세요.\n\n"
            f"1. 사업 개요 - 무엇으로 수익을 내는가\n"
            f"2. 사업 세그먼트 구성(세그먼트명, 매출 비율, 개요)\n"
            f"3. 수익 모델(스톡형/플로우형/구독/라이선스 등)\n"
            f"4. 경쟁 우위(진입장벽, 브랜드, 기술, 네트워크 효과 등)\n"
            f"5. 주요 KPI(투자자가 주목해야 할 지표)\n"
            f"6. 성장 전략(중기 경영계획, M&A, 신규사업 등)\n"
            f"7. 비즈니스 리스크(구조적 리스크, 의존도 등)\n\n"
            f"JSON 형식으로 답변:\n"
            f'{{\n'
            f'  "overview": "사업개요 텍스트",\n'
            f'  "segments": [\n'
            f'    {{"name": "세그먼트명", "revenue_share": "매출비율(예: 40%)", "description": "개요"}}\n'
            f'  ],\n'
            f'  "revenue_model": "수익 모델 설명",\n'
            f'  "competitive_advantages": ["우위1", "우위2"],\n'
            f'  "key_metrics": ["KPI1", "KPI2"],\n'
            f'  "growth_strategy": ["전략1", "전략2"],\n'
            f'  "risks": ["리스크1", "리스크2"]\n'
            f'}}'
        )
    return (
        f"{context_block}"
        f"Analyze the business model of {symbol}{name_part} using web and X (Twitter) sources. Provide:\n\n"
        f"1. Business overview (how the company makes money)\n"
        f"2. Business segments (name, revenue share, description)\n"
        f"3. Revenue model (recurring/transactional/subscription/licensing etc.)\n"
        f"4. Competitive advantages (moats, barriers to entry, brand, technology)\n"
        f"5. Key metrics (KPIs investors should watch)\n"
        f"6. Growth strategy (M&A, new markets, product roadmap)\n"
        f"7. Business risks (structural risks, dependencies)\n\n"
        f"Respond in JSON:\n"
        f'{{\n'
        f'  "overview": "business overview text",\n'
        f'  "segments": [\n'
        f'    {{"name": "Segment Name", "revenue_share": "e.g. 40%", "description": "overview"}}\n'
        f'  ],\n'
        f'  "revenue_model": "description of revenue model",\n'
        f'  "competitive_advantages": ["advantage1", "advantage2"],\n'
        f'  "key_metrics": ["KPI1", "KPI2"],\n'
        f'  "growth_strategy": ["strategy1", "strategy2"],\n'
        f'  "risks": ["risk1", "risk2"]\n'
        f'}}'
    )


# ---------------------------------------------------------------------------
# Public search functions
# ---------------------------------------------------------------------------

def synthesize_text(prompt: str, timeout: int = 20) -> str:
    """Pure text synthesis via Grok API (no search tools). KIK-452.

    Used for summarizing graph context data from the knowledge graph.
    Delegates to _call_grok_api with use_tools=False.
    Does NOT update _error_state -- this is an auxiliary call; resets
    any state change made by _call_grok_api before returning.

    Parameters
    ----------
    prompt : str
        Synthesis prompt (in Korean or English).
    timeout : int
        Request timeout in seconds.

    Returns
    -------
    str
        Generated text, or "" if unavailable/error.
    """
    if not _get_api_key():
        return ""
    try:
        result = _call_grok_api(prompt, timeout=timeout, use_tools=False)
        # Reset error state: this call is auxiliary and should not affect
        # the main error state used by other callers.
        reset_error_state()
        return result
    except Exception:
        return ""


def search_business(
    symbol: str,
    company_name: str = "",
    timeout: int = 60,
    context: str = "",
) -> dict:
    """Research a company's business model via X and web search.

    Parameters
    ----------
    symbol : str
        Ticker symbol (e.g. "7751.T", "AAPL").
    company_name : str
        Company name for prompt accuracy.
    timeout : int
        Request timeout in seconds.

    Returns
    -------
    dict
        See EMPTY_BUSINESS for the schema.
    """
    raw_text = _call_grok_api(_build_business_prompt(symbol, company_name, context=context), timeout)
    if not raw_text:
        return dict(EMPTY_BUSINESS)

    result = dict(EMPTY_BUSINESS)
    result["raw_response"] = raw_text

    parsed = _parse_json_response(raw_text)
    if not parsed:
        return result

    if isinstance(parsed.get("overview"), str):
        result["overview"] = parsed["overview"]

    segments = parsed.get("segments")
    if isinstance(segments, list):
        validated = []
        for seg in segments:
            if isinstance(seg, dict):
                validated.append({
                    "name": seg.get("name", "") if isinstance(seg.get("name"), str) else "",
                    "revenue_share": seg.get("revenue_share", "") if isinstance(seg.get("revenue_share"), str) else "",
                    "description": seg.get("description", "") if isinstance(seg.get("description"), str) else "",
                })
        result["segments"] = validated

    if isinstance(parsed.get("revenue_model"), str):
        result["revenue_model"] = parsed["revenue_model"]
    if isinstance(parsed.get("competitive_advantages"), list):
        result["competitive_advantages"] = parsed["competitive_advantages"]
    if isinstance(parsed.get("key_metrics"), list):
        result["key_metrics"] = parsed["key_metrics"]
    if isinstance(parsed.get("growth_strategy"), list):
        result["growth_strategy"] = parsed["growth_strategy"]
    if isinstance(parsed.get("risks"), list):
        result["risks"] = parsed["risks"]

    return result
