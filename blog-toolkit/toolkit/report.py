"""⑦ 매일 리포트: 순위 변화 + 급상승 키워드를 모아 한 번에 알려준다."""
from __future__ import annotations

import datetime as dt

from . import config, rank, storage, trends


def build(rank_rows: list[dict], rising_rows: list[dict], date: str) -> str:
    lines = [f"📊 블로그 일일 리포트 ({date})", ""]
    lines.append("■ 키워드 순위")
    if rank_rows:
        for r in rank_rows:
            now = f"{r['rank']}위" if r["rank"] else "100위 밖"
            lines.append(f"- {r['keyword']}: {now} ({r['change']})")
    else:
        lines.append("- 추적 중인 키워드가 없어요")
    lines.append("")
    lines.append("■ 급상승 키워드 (최근 7일 vs 이전 4주)")
    if rising_rows:
        for r in rising_rows[:10]:
            g = "신규" if r["growth"] == float("inf") else f"x{r['growth']}"
            lines.append(f"- {r['keyword']} {g}")
    else:
        lines.append("- 특별히 오른 키워드가 없어요")
    return "\n".join(lines)


def run(max_rank: int = 100, min_growth: float = 1.3) -> str:
    date = dt.date.today().isoformat()
    blog_url = config.get("MY_BLOG_URL")
    rank_rows = rank.track_all(blog_url, max_rank, date) if blog_url else []
    rising_rows = trends.rising(storage.watch_keywords(), min_growth=min_growth)
    return build(rank_rows, rising_rows, date)
