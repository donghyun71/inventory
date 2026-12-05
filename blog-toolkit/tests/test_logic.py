import base64
import datetime as dt
import hashlib
import hmac

import pytest

from toolkit import competition, keywords, naver_api, rank, report, seo_check, storage, trends


@pytest.fixture(autouse=True)
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(storage.config, "DB_PATH", tmp_path / "t.db")
    for k in ["NAVER_AD_API_KEY", "NAVER_AD_SECRET_KEY", "NAVER_AD_CUSTOMER_ID",
              "NAVER_CLIENT_ID", "NAVER_CLIENT_SECRET"]:
        monkeypatch.setenv(k, "x")


def test_signature_matches_spec():
    expected = base64.b64encode(hmac.new(b"sec", b"123.GET./keywordstool", hashlib.sha256).digest()).decode()
    assert naver_api.searchad_signature("123", "GET", "/keywordstool", "sec") == expected


def test_parse_count():
    assert naver_api._parse_count("< 10") == 5
    assert naver_api._parse_count(1200) == 1200
    assert naver_api._parse_count("3,400") == 3400


def test_clean_html():
    assert naver_api.clean("<b>아이패드</b> &amp; 굿노트") == "아이패드 & 굿노트"


def test_discover_scores_and_sorts(monkeypatch):
    monkeypatch.setattr(naver_api, "keyword_tool", lambda s: [
        {"keyword": "A", "pc": 100, "mobile": 900, "total": 1000, "ad_competition": "낮음"},
        {"keyword": "B", "pc": 1000, "mobile": 9000, "total": 10000, "ad_competition": "높음"},
        {"keyword": "C", "pc": 1, "mobile": 1, "total": 2, "ad_competition": "낮음"},
    ])
    monkeypatch.setattr(naver_api, "blog_doc_count", lambda k: {"A": 500, "B": 200000}[k])
    rows = keywords.discover(["x"], min_volume=300)
    assert [r["keyword"] for r in rows] == ["A", "B"]
    assert rows[0]["grade"] == "🟢 황금" and rows[1]["grade"] == "🔴 레드오션"


@pytest.mark.parametrize("url,expected", [
    ("https://blog.naver.com/myid", "myid"),
    ("https://blog.naver.com/myid/223344", "myid"),
    ("https://blog.naver.com/PostList.naver?blogId=myid", "myid"),
    ("https://abc.tistory.com/12", "abc.tistory.com"),
])
def test_blog_id(url, expected):
    assert rank.blog_id_from_url(url) == expected


def test_match_not_prefix():
    assert rank._matches({"link": "https://blog.naver.com/myid/1"}, "myid")
    assert not rank._matches({"link": "https://blog.naver.com/myid2/1"}, "myid")
    assert rank._matches({"link": "x", "bloggerlink": "blog.naver.com/myid"}, "myid")


def test_find_rank_paginates(monkeypatch):
    def fake(q, display, start, sort):
        items = [{"link": f"https://blog.naver.com/other/{start + i}", "title": "t"} for i in range(display)]
        if start == 101:
            items[4] = {"link": "https://blog.naver.com/me/9", "title": "내 글"}
        return {"items": items}
    monkeypatch.setattr(naver_api, "blog_search", fake)
    assert rank.find_rank("k", "me", 200)["rank"] == 105
    assert rank.find_rank("k", "me", 100)["rank"] is None


def test_track_all_records_change(monkeypatch):
    storage.add_tracked("k")
    ranks = iter([{"rank": 10, "link": "", "title": ""}, {"rank": 4, "link": "", "title": ""}])
    monkeypatch.setattr(rank, "find_rank", lambda *a: next(ranks))
    rank.track_all("https://blog.naver.com/me", date="2026-12-01")
    res = rank.track_all("https://blog.naver.com/me", date="2026-12-02")
    assert res[0]["change"] == "▲6"
    assert len(storage.rank_history("k")) == 2


def test_rank_change():
    assert rank.rank_change(None, 3) == "🆕 진입"
    assert rank.rank_change(3, None) == "⬇️ 이탈"
    assert rank.rank_change(5, 8) == "▼3"


def test_growth():
    series = [("d", 10.0)] * 28 + [("d", 20.0)] * 7
    assert trends.growth(series) == 2.0
    assert trends.growth([("d", 1.0)] * 3) is None
    assert trends.growth([("d", 0.0)] * 28 + [("d", 5.0)] * 7) == float("inf")


def test_rising_filters(monkeypatch):
    monkeypatch.setattr(naver_api, "datalab_trend", lambda kws, s, e: {
        "up": [("d", 10.0)] * 28 + [("d", 30.0)] * 7,
        "flat": [("d", 10.0)] * 35,
    })
    res = trends.rising(["up", "flat"], today=dt.date(2026, 12, 5))
    assert [r["keyword"] for r in res] == ["up"]


def test_competition_verdict(monkeypatch):
    monkeypatch.setattr(naver_api, "blog_search", lambda *a, **k: {"total": 999, "items": [
        {"title": "a", "bloggername": "x", "postdate": "20240101", "link": "https://blog.naver.com/x/1"},
        {"title": "b", "bloggername": "y", "postdate": "20241201", "link": "https://y.tistory.com/1"},
    ]})
    res = competition.analyze("k", today=dt.date(2026, 12, 5))
    assert res["old_share"] == 1.0 and res["unique_bloggers"] == 2
    assert res["verdict"].startswith("🟢")


def test_seo_check_good_draft():
    body = "\n\n".join(["성수동 브런치 카페 소개 " + "가" * 400] + ["성수동 브런치 카페 이야기 " + "나" * 300] * 4
                       + ["성수 카페거리 서울숲 근처 브런치"])
    res = seo_check.check("성수동 브런치 카페 솔직 후기 메뉴 가격 총정리", body, "성수동 브런치 카페",
                          ["성수 카페거리", "서울숲 근처 브런치"], image_count=8)
    assert res["score"] == 100, res["items"]


def test_seo_check_bad_draft():
    res = seo_check.check("짧은제목", "본문", "성수동 브런치", [], 0)
    assert res["score"] < 20


def test_report_build():
    text = report.build([{"keyword": "k", "rank": None, "change": "⬇️ 이탈"}],
                        [{"keyword": "up", "growth": float("inf")}], "2026-12-05")
    assert "100위 밖" in text and "up 신규" in text
