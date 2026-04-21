"""그래프 컨텍스트 출력용 Markdown 포매팅 (KIK-411/427/428).

원시 그래프 이력 dict를 신선도 라벨, 커뮤니티 정보, 액션 지시문이 포함된
사람이 읽기 쉬운 markdown으로 변환한다.
"""

from src.data.context.freshness import (
    _action_directive,
    _best_freshness,
    freshness_action,
    freshness_label,
)


def _format_context(symbol: str, history: dict, skill: str, reason: str,
                    relationship: str) -> str:
    """그래프 컨텍스트를 신선도 라벨과 함께 markdown으로 포매팅 (KIK-427/428)."""
    lines = [f"## 과거 경위: {symbol} ({relationship})"]

    # 요약용 데이터 타입별 신선도 추적
    freshness_map: dict[str, str] = {}  # data_type -> label

    # Screens
    for s in history.get("screens", [])[:3]:
        d = s.get("date", "?")
        fl = freshness_label(d)
        lines.append(f"- [{fl}] {d} {s.get('preset', '')} "
                     f"스크리닝 ({s.get('region', '')})")
        freshness_map.setdefault("스크리닝", fl)

    # Reports
    for r in history.get("reports", [])[:2]:
        d = r.get("date", "?")
        fl = freshness_label(d)
        verdict = r.get("verdict", "")
        score = r.get("score", "")
        lines.append(f"- [{fl}] {d} 리포트: 스코어 {score}, {verdict}")
        freshness_map.setdefault("리포트", fl)

    # Trades
    for t in history.get("trades", [])[:3]:
        d = t.get("date", "?")
        fl = freshness_label(d)
        action = "매수" if t.get("type") == "buy" else "매도"
        lines.append(f"- [{fl}] {d} {action}: "
                     f"{t.get('shares', '')}주 @ {t.get('price', '')}")
        freshness_map.setdefault("거래", fl)

    # Health checks
    for h in history.get("health_checks", [])[:1]:
        d = h.get("date", "?")
        fl = freshness_label(d)
        lines.append(f"- [{fl}] {d} 헬스체크 실시")
        freshness_map.setdefault("헬스체크", fl)

    # Notes
    for n in history.get("notes", [])[:3]:
        content = (n.get("content", "") or "")[:50]
        lines.append(f"- 메모({n.get('type', '')}): {content}")

    # Themes
    themes = history.get("themes", [])
    if themes:
        lines.append(f"- 테마: {', '.join(themes[:5])}")

    # Community (KIK-549)
    try:
        from src.data.graph_query.community import get_stock_community
        comm = get_stock_community(symbol)
        if comm:
            peers = comm.get("peers", [])[:5]
            lines.append(f"- 커뮤니티: {comm['name']} ({comm['size']}종목)")
            if peers:
                lines.append(f"  동일 클러스터: {', '.join(peers)}")
    except Exception:
        pass

    # Researches
    for r in history.get("researches", [])[:2]:
        d = r.get("date", "?")
        fl = freshness_label(d)
        summary = (r.get("summary", "") or "")[:50]
        lines.append(f"- [{fl}] {d} 리서치({r.get('research_type', '')}): "
                     f"{summary}")
        freshness_map.setdefault("리서치", fl)

    if len(lines) == 1:
        lines.append("- (과거 데이터 없음)")

    # 신선도 요약 (KIK-427)
    if freshness_map:
        lines.append("")
        lines.append("### 신선도 요약")
        for dtype, fl in freshness_map.items():
            lines.append(f"- {dtype}: [{fl}] → {freshness_action(fl)}")

    # KIK-428: 전체 신선도 기반 액션 지시문을 앞에 추가
    overall = _best_freshness(list(freshness_map.values())) if freshness_map else "NONE"
    lines.insert(0, _action_directive(overall) + "\n")

    lines.append(f"\n**권장**: {skill} ({reason})")
    return "\n".join(lines)


def _format_market_context(mc: dict) -> str:
    """시황 컨텍스트를 신선도 라벨과 함께 markdown으로 포매팅 (KIK-427/428)."""
    d = mc.get("date", "?")
    fl = freshness_label(d)
    lines = [_action_directive(fl) + "\n"]
    lines.append(f"## 최근 시황 컨텍스트 [{fl}]")
    lines.append(f"- 취득일: {d} → {freshness_action(fl)}")
    for idx in mc.get("indices", [])[:5]:
        if isinstance(idx, dict):
            name = idx.get("name", idx.get("symbol", "?"))
            price = idx.get("price", idx.get("close", "?"))
            lines.append(f"- {name}: {price}")
    lines.append("\n**권장**: market-research (시황 조회)")
    return "\n".join(lines)
