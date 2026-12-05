"""⑥ 글 SEO 점검기: 발행 전 초안을 블로그 검색 노출 관점에서 점검한다.

기준은 블로거들이 널리 쓰는 경험칙이며 네이버 공식 기준이 아니다.
"""
from __future__ import annotations

import re


def _count(text: str, word: str) -> int:
    return text.count(word) if word else 0


def check(title: str, body: str, main_kw: str, sub_kws: list[str] | None = None,
          image_count: int = 0) -> dict:
    sub_kws = [k.strip() for k in (sub_kws or []) if k.strip()]
    main_kw = main_kw.strip()
    chars = len(re.sub(r"\s", "", body))
    paragraphs = [p for p in re.split(r"\n\s*\n", body) if p.strip()]
    first_para = paragraphs[0] if paragraphs else ""
    kw_in_body = _count(body, main_kw)

    items = []

    def add(name: str, ok: bool, weight: int, detail: str, warn: bool = False):
        items.append({"항목": name, "결과": "✅" if ok else ("⚠️" if warn else "❌"),
                      "점수": weight if ok else (weight // 2 if warn else 0), "배점": weight, "설명": detail})

    tlen = len(title)
    add("제목 길이", 15 <= tlen <= 40, 10, f"{tlen}자 (권장 15~40자)", warn=10 <= tlen <= 50)
    add("제목에 메인 키워드", bool(main_kw) and main_kw in title, 20,
        "포함" if main_kw in title else "제목에 메인 키워드를 넣으세요")
    pos = title.find(main_kw) if main_kw else -1
    add("키워드를 제목 앞쪽에", 0 <= pos <= 10, 10,
        f"{pos + 1}번째 글자부터" if pos >= 0 else "없음", warn=pos > 10)
    add("본문 분량", chars >= 1500, 15, f"공백 제외 {chars:,}자 (권장 1,500자 이상)", warn=chars >= 1000)
    add("본문 키워드 횟수", 3 <= kw_in_body <= 8, 15,
        f"{kw_in_body}회 (권장 3~8회, 과하면 반복 어뷰징으로 보일 수 있어요)",
        warn=kw_in_body in (2, 9, 10))
    add("첫 문단에 키워드", bool(main_kw) and main_kw in first_para, 10,
        "포함" if main_kw in first_para else "도입부에 메인 키워드를 자연스럽게 넣으세요")
    missing = [k for k in sub_kws if k not in body]
    add("서브 키워드 포함", bool(sub_kws) and not missing, 10,
        "모두 포함" if sub_kws and not missing else
        (f"빠진 키워드: {', '.join(missing)}" if sub_kws else "서브 키워드를 입력하면 점검해요"),
        warn=bool(sub_kws) and len(missing) < len(sub_kws))
    add("이미지 수", image_count >= 5, 5, f"{image_count}장 (권장 5장 이상, 직접 찍은 사진)",
        warn=image_count >= 3)
    add("문단 나누기", len(paragraphs) >= 5, 5, f"{len(paragraphs)}개 문단 (권장 5개 이상)",
        warn=len(paragraphs) >= 3)

    total = sum(i["점수"] for i in items)
    return {"score": total, "items": items, "chars": chars, "keyword_count": kw_in_body}
