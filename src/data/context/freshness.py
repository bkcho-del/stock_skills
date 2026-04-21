"""그래프 컨텍스트용 신선도 라벨 및 임계값 로직 (KIK-427/428).

캐시된 컨텍스트가 얼마나 오래되었는지, LLM이 어떤 액션을 취해야 하는지
(재수집 스킵, 차분 업데이트, 전체 재수집) 판단한다.
"""

import os
from datetime import date, datetime


def _fresh_hours() -> int:
    """Return CONTEXT_FRESH_HOURS threshold (default 24)."""
    try:
        return int(os.environ.get("CONTEXT_FRESH_HOURS", "24"))
    except (ValueError, TypeError):
        return 24


def _recent_hours() -> int:
    """Return CONTEXT_RECENT_HOURS threshold (default 168 = 7 days)."""
    try:
        return int(os.environ.get("CONTEXT_RECENT_HOURS", "168"))
    except (ValueError, TypeError):
        return 168


def _days_since(date_str: str) -> int:
    """Return days between date_str and today. Returns 9999 on parse error."""
    try:
        d = datetime.strptime(date_str[:10], "%Y-%m-%d").date()
        return (date.today() - d).days
    except (ValueError, TypeError):
        return 9999


def _hours_since(date_str: str) -> float:
    """Return hours between date_str and now. Returns 999999 on parse error."""
    try:
        d = datetime.strptime(date_str[:10], "%Y-%m-%d")
        return (datetime.now() - d).total_seconds() / 3600
    except (ValueError, TypeError):
        return 999999


def freshness_label(date_str: str) -> str:
    """Return freshness label for a date string.

    Returns one of: FRESH, RECENT, STALE, NONE.
    """
    if not date_str:
        return "NONE"
    h = _hours_since(date_str)
    if h <= _fresh_hours():
        return "FRESH"
    if h <= _recent_hours():
        return "RECENT"
    return "STALE"


def freshness_action(label: str) -> str:
    """Return recommended action for a freshness label."""
    return {
        "FRESH": "컨텍스트 사용",
        "RECENT": "차분 모드 권장",
        "STALE": "풀 재취득 권장",
        "NONE": "신규 취득",
    }.get(label, "신규 취득")


def _action_directive(label: str) -> str:
    """Return action directive string for a freshness label.

    Placed at the top of context output so LLM immediately knows
    whether to run a skill or use existing context (KIK-428).
    """
    return {
        "FRESH": "⛔ FRESH — 스킬 실행 불필요. 이 컨텍스트만으로 답변.",
        "RECENT": "⚡ RECENT — 차분 모드로 경량 업데이트.",
        "STALE": "🔄 STALE — 풀 재취득. 스킬 실행.",
        "NONE": "🆕 NONE — 데이터 없음. 스킬 실행.",
    }.get(label, "🆕 NONE — 데이터 없음. 스킬 실행.")


def _best_freshness(labels: list[str]) -> str:
    """Return the freshest (best) label from a list."""
    priority = {"FRESH": 0, "RECENT": 1, "STALE": 2, "NONE": 3}
    if not labels:
        return "NONE"
    return min(labels, key=lambda l: priority.get(l, 3))
