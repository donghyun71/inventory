"""② 순위 추적기: 내 블로그 글이 키워드 검색에서 몇 위인지 기록한다.

네이버 검색 API(블로그, 정확도순) 결과 기준이다. 실제 통합검색·VIEW 화면 순서와는
차이가 있을 수 있으니 '추세'를 보는 용도로 쓴다.
"""
from __future__ import annotations

import datetime as dt
import re

from . import naver_api, storage


def blog_id_from_url(url: str) -> str:
    url = url.strip()
    m = re.search(r"blog\.naver\.com/(?:PostList\.naver\?blogId=)?([A-Za-z0-9_\-]+)", url)
    if m:
        return m.group(1)
    m = re.search(r"https?://([A-Za-z0-9\-]+)\.tistory\.com", url)
    if m:
        return f"{m.group(1)}.tistory.com"
    return url.rstrip("/").split("/")[-1]


def _matches(item: dict, blog_id: str) -> bool:
    link = f"{item.get('link', '')} {item.get('bloggerlink', '')} "
    if blog_id.endswith(".tistory.com"):
        return blog_id in link
    bid = re.escape(blog_id)
    return bool(re.search(rf"blog\.naver\.com/{bid}[/?\s]|blogId={bid}[&\s]", link))


def find_rank(keyword: str, blog_id: str, max_rank: int = 100) -> dict:
    """키워드 검색 결과에서 내 블로그 글이 처음 나오는 순위. 없으면 rank=None."""
    max_rank = min(max_rank, 1000)
    start = 1
    while start <= max_rank:
        display = min(100, max_rank - start + 1)
        data = naver_api.blog_search(keyword, display=display, start=start, sort="sim")
        items = data.get("items", [])
        for i, item in enumerate(items):
            if _matches(item, blog_id):
                return {"rank": start + i, "link": item.get("link", ""), "title": item.get("title", "")}
        if len(items) < display:
            break
        start += display
    return {"rank": None, "link": "", "title": ""}


def track_all(blog_url: str, max_rank: int = 100, date: str | None = None) -> list[dict]:
    """추적 중인 모든 키워드의 오늘 순위를 저장하고 전일 대비 변화를 돌려준다."""
    date = date or dt.date.today().isoformat()
    blog_id = blog_id_from_url(blog_url)
    results = []
    for kw in storage.tracked_keywords():
        r = find_rank(kw, blog_id, max_rank)
        prev = storage.previous_rank(kw, date)
        storage.save_rank(date, kw, r["rank"], r["link"], r["title"])
        results.append({"keyword": kw, **r, "prev": prev, "change": rank_change(prev, r["rank"])})
    return results


def rank_change(prev: int | None, now: int | None) -> str:
    if prev is None and now is None:
        return "-"
    if prev is None:
        return "🆕 진입"
    if now is None:
        return "⬇️ 이탈"
    diff = prev - now
    if diff > 0:
        return f"▲{diff}"
    if diff < 0:
        return f"▼{-diff}"
    return "="
