"""⑤ 경쟁 분석: 키워드 상위 블로그 글이 얼마나 오래됐고 누가 쓰는지 본다."""
from __future__ import annotations

import datetime as dt

from . import naver_api


def analyze(keyword: str, top: int = 10, today: dt.date | None = None) -> dict:
    today = today or dt.date.today()
    data = naver_api.blog_search(keyword, display=top, sort="sim")
    posts = []
    for i, item in enumerate(data.get("items", []), 1):
        try:
            posted = dt.datetime.strptime(item.get("postdate", ""), "%Y%m%d").date()
            age = (today - posted).days
        except ValueError:
            posted, age = None, None
        posts.append({
            "rank": i,
            "title": item.get("title", ""),
            "blogger": item.get("bloggername", ""),
            "postdate": posted.isoformat() if posted else "",
            "age_days": age,
            "link": item.get("link", ""),
            "platform": "네이버" if "blog.naver.com" in item.get("link", "") else "기타",
        })
    ages = [p["age_days"] for p in posts if p["age_days"] is not None]
    avg_age = round(sum(ages) / len(ages)) if ages else None
    old_share = round(sum(a > 365 for a in ages) / len(ages), 2) if ages else 0
    return {
        "keyword": keyword,
        "total_docs": int(data.get("total", 0)),
        "posts": posts,
        "avg_age_days": avg_age,
        "old_share": old_share,
        "unique_bloggers": len({p["blogger"] for p in posts}),
        "verdict": verdict(avg_age, old_share),
    }


def verdict(avg_age: int | None, old_share: float) -> str:
    if avg_age is None:
        return "데이터가 부족해요."
    if old_share >= 0.5:
        return "🟢 상위 글 절반 이상이 1년 넘은 글이에요. 최신 정보로 쓰면 진입 기회가 있어요."
    if avg_age <= 30:
        return "🔴 상위가 한 달 이내 최신 글로 채워져 있어요. 경쟁이 치열하니 세부 키워드를 노려보세요."
    return "🟡 보통이에요. 상위 글보다 더 구체적인 정보(가격·후기·사진)로 차별화하세요."
