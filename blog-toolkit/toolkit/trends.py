"""④ 트렌드 알림: 내 분야 키워드 중 최근 검색이 급상승한 것을 찾는다."""
from __future__ import annotations

import datetime as dt
from statistics import mean

from . import naver_api


def growth(series: list[tuple[str, float]], recent_days: int = 7, base_days: int = 28) -> float | None:
    """최근 N일 평균 ÷ 그 이전 M일 평균. 기준 구간이 0이면 None."""
    values = [v for _, v in series]
    if len(values) < recent_days + 1:
        return None
    recent = values[-recent_days:]
    base = values[-(recent_days + base_days):-recent_days]
    base_avg = mean(base) if base else 0
    if base_avg <= 0:
        return None if mean(recent) <= 0 else float("inf")
    return round(mean(recent) / base_avg, 2)


def rising(keywords: list[str], recent_days: int = 7, base_days: int = 28,
           min_growth: float = 1.3, today: dt.date | None = None) -> list[dict]:
    """키워드별 성장률을 계산해 min_growth 이상만 높은 순으로."""
    if not keywords:
        return []
    end = (today or dt.date.today()) - dt.timedelta(days=1)
    start = end - dt.timedelta(days=recent_days + base_days - 1)
    data = naver_api.datalab_trend(keywords, start.isoformat(), end.isoformat())
    rows = []
    for kw, series in data.items():
        g = growth(series, recent_days, base_days)
        if g is not None and g >= min_growth:
            rows.append({"keyword": kw, "growth": g, "series": series})
    return sorted(rows, key=lambda r: r["growth"], reverse=True)


def field_candidates(seeds: list[str], top_n: int = 20) -> list[str]:
    """분야 시드 → 검색량 많은 연관 키워드 top_n (트렌드 감시 후보)."""
    rows = naver_api.keyword_tool(seeds)
    rows.sort(key=lambda r: r["total"], reverse=True)
    return [r["keyword"] for r in rows[:top_n]]
