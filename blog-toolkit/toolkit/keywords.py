"""① 키워드 발굴기: 검색량은 많고 발행 문서는 적은 키워드를 찾는다."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from . import naver_api

# 검색량 ÷ 블로그 문서 수 기준 등급 (블로거들이 흔히 쓰는 경험칙, 앱에서 조정 가능)
DEFAULT_GRADES = [(1.0, "🟢 황금"), (0.3, "🔵 좋음"), (0.1, "🟡 보통"), (0.0, "🔴 레드오션")]


def grade(ratio: float, grades=DEFAULT_GRADES) -> str:
    for threshold, label in grades:
        if ratio >= threshold:
            return label
    return grades[-1][1]


def score_rows(rows: list[dict], grades=DEFAULT_GRADES) -> list[dict]:
    for r in rows:
        docs = max(int(r.get("docs", 0)), 1)
        r["ratio"] = round(r["total"] / docs, 3)
        r["grade"] = grade(r["ratio"], grades)
    return sorted(rows, key=lambda r: (r["ratio"], r["total"]), reverse=True)


def discover(seeds: list[str], min_volume: int = 300, max_volume: int = 0,
             limit: int = 30, grades=DEFAULT_GRADES) -> list[dict]:
    """시드 키워드 → 연관 키워드 + 검색량 → 상위 후보의 블로그 문서 수 조회 → 점수순 정렬."""
    rows = naver_api.keyword_tool(seeds)
    rows = [r for r in rows if r["total"] >= min_volume and (not max_volume or r["total"] <= max_volume)]
    rows.sort(key=lambda r: r["total"], reverse=True)
    rows = rows[:limit]
    with ThreadPoolExecutor(max_workers=5) as pool:
        counts = list(pool.map(lambda r: naver_api.blog_doc_count(r["keyword"]), rows))
    for r, n in zip(rows, counts):
        r["docs"] = n
    return score_rows(rows, grades)
