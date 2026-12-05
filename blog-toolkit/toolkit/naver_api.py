"""네이버 공식 API 클라이언트: 검색광고(키워드 도구), 검색(블로그), 데이터랩(검색어 트렌드)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import time

import requests

from . import config

SEARCHAD_BASE = "https://api.searchad.naver.com"
OPENAPI_BASE = "https://openapi.naver.com"
TIMEOUT = 15


class NaverAPIError(RuntimeError):
    pass


def _check(resp: requests.Response) -> dict:
    if resp.status_code != 200:
        raise NaverAPIError(f"네이버 API 오류 {resp.status_code}: {resp.text[:300]}")
    return resp.json()


# ---------------- 검색광고 API: 키워드 도구 ----------------

def searchad_signature(timestamp: str, method: str, uri: str, secret: str) -> str:
    message = f"{timestamp}.{method}.{uri}"
    digest = hmac.new(secret.encode(), message.encode(), hashlib.sha256).digest()
    return base64.b64encode(digest).decode()


def _parse_count(value) -> int:
    """'< 10' 같은 값은 5로 본다."""
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str) and "<" in value:
        return 5
    try:
        return int(str(value).replace(",", ""))
    except ValueError:
        return 0


def keyword_tool(hint_keywords: list[str]) -> list[dict]:
    """연관 키워드와 월간 검색량(PC/모바일)을 돌려준다. 힌트 키워드는 최대 5개."""
    config.require("NAVER_AD_API_KEY", "NAVER_AD_SECRET_KEY", "NAVER_AD_CUSTOMER_ID")
    hints = [k.replace(" ", "") for k in hint_keywords if k.strip()][:5]
    if not hints:
        return []
    uri = "/keywordstool"
    ts = str(int(time.time() * 1000))
    headers = {
        "X-Timestamp": ts,
        "X-API-KEY": config.get("NAVER_AD_API_KEY"),
        "X-Customer": config.get("NAVER_AD_CUSTOMER_ID"),
        "X-Signature": searchad_signature(ts, "GET", uri, config.get("NAVER_AD_SECRET_KEY")),
    }
    params = {"hintKeywords": ",".join(hints), "showDetail": "1"}
    data = _check(requests.get(SEARCHAD_BASE + uri, headers=headers, params=params, timeout=TIMEOUT))
    rows = []
    for item in data.get("keywordList", []):
        pc = _parse_count(item.get("monthlyPcQcCnt"))
        mo = _parse_count(item.get("monthlyMobileQcCnt"))
        rows.append({
            "keyword": item.get("relKeyword", ""),
            "pc": pc,
            "mobile": mo,
            "total": pc + mo,
            "ad_competition": item.get("compIdx", ""),
        })
    return rows


# ---------------- 검색 API: 블로그 ----------------

def _openapi_headers() -> dict:
    config.require("NAVER_CLIENT_ID", "NAVER_CLIENT_SECRET")
    return {
        "X-Naver-Client-Id": config.get("NAVER_CLIENT_ID"),
        "X-Naver-Client-Secret": config.get("NAVER_CLIENT_SECRET"),
    }


_TAG = re.compile(r"<[^>]+>")


def clean(text: str) -> str:
    return (_TAG.sub("", text or "")
            .replace("&quot;", '"').replace("&amp;", "&")
            .replace("&lt;", "<").replace("&gt;", ">").replace("&#39;", "'"))


def blog_search(query: str, display: int = 10, start: int = 1, sort: str = "sim") -> dict:
    """블로그 검색. display ≤ 100, start ≤ 1000."""
    params = {"query": query, "display": min(display, 100), "start": min(start, 1000), "sort": sort}
    data = _check(requests.get(f"{OPENAPI_BASE}/v1/search/blog.json",
                               headers=_openapi_headers(), params=params, timeout=TIMEOUT))
    for item in data.get("items", []):
        item["title"] = clean(item.get("title", ""))
        item["description"] = clean(item.get("description", ""))
    return data


def blog_doc_count(query: str) -> int:
    return int(blog_search(query, display=1).get("total", 0))


# ---------------- 데이터랩: 검색어 트렌드 ----------------

def datalab_trend(keywords: list[str], start_date: str, end_date: str,
                  time_unit: str = "date") -> dict[str, list[tuple[str, float]]]:
    """키워드별 상대 검색 추이. 한 번에 최대 5개 그룹."""
    result: dict[str, list[tuple[str, float]]] = {}
    headers = {**_openapi_headers(), "Content-Type": "application/json"}
    for i in range(0, len(keywords), 5):
        chunk = keywords[i:i + 5]
        body = {
            "startDate": start_date,
            "endDate": end_date,
            "timeUnit": time_unit,
            "keywordGroups": [{"groupName": k, "keywords": [k]} for k in chunk],
        }
        data = _check(requests.post(f"{OPENAPI_BASE}/v1/datalab/search",
                                    headers=headers, json=body, timeout=TIMEOUT))
        for group in data.get("results", []):
            result[group["title"]] = [(d["period"], float(d["ratio"])) for d in group.get("data", [])]
    return result
