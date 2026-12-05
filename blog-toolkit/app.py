"""블로그 성장 툴킷 - Streamlit 앱.

    streamlit run app.py
"""
import os

import pandas as pd
import streamlit as st

# Streamlit Cloud의 Secrets를 환경변수로 옮긴다 (로컬에선 .env 사용)
try:
    for k, v in st.secrets.items():
        if isinstance(v, str):
            os.environ.setdefault(k, v)
except Exception:
    pass

from toolkit import (ai_helper, competition, config, keywords, naver_api, notify,  # noqa: E402
                     rank, report, seo_check, storage, trends)

st.set_page_config(page_title="블로그 성장 툴킷", page_icon="📈", layout="wide")
st.title("📈 블로그 성장 툴킷")
st.caption("네이버 공식 API 기반 · 키워드 발굴 / 순위 추적 / AI 기획 / 트렌드 / 경쟁 분석 / SEO 점검")


def safe(fn, *args, **kwargs):
    """API 오류를 화면에 친절하게 보여준다."""
    try:
        return fn(*args, **kwargs)
    except (config.ConfigError, naver_api.NaverAPIError, ai_helper.AIError) as e:
        st.error(str(e))
    except Exception as e:  # 네트워크 등
        st.error(f"오류가 났어요: {e}")
    return None


tabs = st.tabs(["① 키워드 발굴", "② 순위 추적", "③ AI 포스팅", "④ 트렌드",
                "⑤ 경쟁 분석", "⑥ SEO 점검", "⑦ 일일 리포트"])

# ---------------- ① 키워드 발굴 ----------------
with tabs[0]:
    st.subheader("검색은 많고, 글은 적은 키워드 찾기")
    seeds = st.text_input("시드 키워드 (쉼표로 최대 5개)", "아이패드 필기앱, 굿노트")
    c1, c2, c3 = st.columns(3)
    min_vol = c1.number_input("최소 월간 검색량", 0, 1_000_000, 300, step=100)
    max_vol = c2.number_input("최대 월간 검색량 (0=제한 없음)", 0, 10_000_000, 0, step=1000)
    limit = c3.slider("분석할 후보 수", 10, 100, 30)
    if st.button("🔍 키워드 찾기", type="primary"):
        with st.spinner("검색량과 문서 수를 조회 중..."):
            rows = safe(keywords.discover, [s.strip() for s in seeds.split(",")],
                        min_vol, max_vol, limit)
        if rows:
            st.session_state["kw_rows"] = rows
    rows = st.session_state.get("kw_rows")
    if rows:
        df = pd.DataFrame(rows)[["grade", "keyword", "total", "pc", "mobile", "docs", "ratio", "ad_competition"]]
        df.columns = ["등급", "키워드", "월간 검색량", "PC", "모바일", "블로그 문서 수", "비율(검색÷문서)", "광고 경쟁"]
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.caption("비율 1 이상 🟢황금 · 0.3 이상 🔵좋음 · 0.1 이상 🟡보통 (경험칙)")
        pick = st.multiselect("추적/관심 목록에 추가", [r["keyword"] for r in rows])
        a1, a2 = st.columns(2)
        if a1.button("② 순위 추적에 추가") and pick:
            for k in pick:
                storage.add_tracked(k)
            st.success(f"{len(pick)}개 추가했어요")
        if a2.button("④ 트렌드 감시에 추가") and pick:
            for k in pick:
                storage.add_watch(k)
            st.success(f"{len(pick)}개 추가했어요")
        st.download_button("CSV 다운로드", df.to_csv(index=False).encode("utf-8-sig"), "keywords.csv")

# ---------------- ② 순위 추적 ----------------
with tabs[1]:
    st.subheader("내 글이 몇 위인지 매일 기록")
    blog_url = st.text_input("내 블로그 주소", config.get("MY_BLOG_URL", "https://blog.naver.com/"))
    c1, c2 = st.columns([3, 1])
    new_kw = c1.text_input("추적할 키워드 추가")
    if c2.button("추가", key="add_tracked") and new_kw:
        storage.add_tracked(new_kw)
    tracked = storage.tracked_keywords()
    if tracked:
        rm = st.multiselect("삭제할 키워드", tracked)
        if st.button("선택 삭제") and rm:
            for k in rm:
                storage.remove_tracked(k)
            st.rerun()
    max_rank = st.select_slider("몇 위까지 찾을까요", [30, 50, 100, 200, 300], 100)
    if st.button("📍 지금 순위 확인", type="primary"):
        with st.spinner("순위 확인 중..."):
            res = safe(rank.track_all, blog_url, max_rank)
        if res:
            df = pd.DataFrame(res)[["keyword", "rank", "change", "title", "link"]]
            df.columns = ["키워드", "순위", "변화", "글 제목", "링크"]
            st.dataframe(df, use_container_width=True, hide_index=True)
    hist = storage.rank_history()
    if hist:
        h = pd.DataFrame(hist).pivot_table(index="date", columns="keyword", values="rank")
        st.markdown("**순위 변화** (낮을수록 상위)")
        st.line_chart(h)
    st.info("검색 API(블로그 탭 정확도순) 기준이라 실제 통합검색 화면과 조금 다를 수 있어요. 추세를 보는 용도로 쓰세요.")

# ---------------- ③ AI 포스팅 도우미 ----------------
with tabs[2]:
    st.subheader("주제만 넣으면 키워드·제목·목차 추천")
    topic = st.text_input("포스팅 주제", "성수동 브런치 카페 다녀온 후기")
    extra = st.text_area("추가 정보 (선택)", placeholder="가게 이름, 메뉴, 가격, 특징 등")
    use_data = st.checkbox("실제 검색량 데이터로 추천 (네이버 API 필요)", value=True)
    seed = st.text_input("데이터 조회용 시드 키워드 (쉼표)", "성수동브런치, 성수카페") if use_data else ""
    if st.button("✨ 기획하기", type="primary"):
        cands = []
        if use_data and seed:
            with st.spinner("키워드 데이터 조회 중..."):
                cands = safe(keywords.discover, [s.strip() for s in seed.split(",")], 100, 0, 25) or []
        with st.spinner("AI가 기획 중..."):
            plan = safe(ai_helper.plan_post, topic, cands, extra)
        if plan:
            st.markdown(f"### 메인 키워드: `{plan.main_keyword}`")
            st.caption(plan.main_reason)
            st.markdown("**서브 키워드:** " + " · ".join(f"`{k}`" for k in plan.sub_keywords))
            st.markdown("**제목 후보**")
            for t in plan.titles:
                st.markdown(f"- {t}")
            st.markdown("**목차**")
            for i, s in enumerate(plan.outline, 1):
                st.markdown(f"{i}. **{s.heading}**\n" + "\n".join(f"   - {p}" for p in s.points))
            st.markdown("**태그:** " + " ".join(f"#{t.lstrip('#')}" for t in plan.tags))
            st.markdown("**주의할 점**")
            for t in plan.tips:
                st.markdown(f"- {t}")

# ---------------- ④ 트렌드 ----------------
with tabs[3]:
    st.subheader("내 분야 급상승 키워드")
    c1, c2 = st.columns([3, 1])
    w = c1.text_input("감시할 키워드 추가")
    if c2.button("추가", key="add_watch") and w:
        storage.add_watch(w)
    field = st.text_input("또는 분야 시드로 후보 자동 추가 (쉼표)", "")
    if st.button("분야 후보 불러오기") and field:
        cands = safe(trends.field_candidates, [s.strip() for s in field.split(",")])
        for k in cands or []:
            storage.add_watch(k)
        if cands:
            st.success(f"{len(cands)}개 추가했어요")
    watch = storage.watch_keywords()
    st.write(f"감시 중: {len(watch)}개", ", ".join(watch[:50]))
    if watch:
        rm = st.multiselect("삭제", watch, key="rm_watch")
        if st.button("선택 삭제", key="rm_watch_btn") and rm:
            for k in rm:
                storage.remove_watch(k)
            st.rerun()
    min_g = st.slider("최소 상승 배율", 1.0, 3.0, 1.3, 0.1)
    if st.button("🔥 급상승 찾기", type="primary") and watch:
        with st.spinner("데이터랩 조회 중..."):
            res = safe(trends.rising, watch, min_growth=min_g)
        if res is not None:
            if not res:
                st.info("기준 이상 오른 키워드가 없어요.")
            for r in res:
                g = "신규 등장" if r["growth"] == float("inf") else f"x{r['growth']}"
                st.markdown(f"**{r['keyword']}** — 최근 7일 {g}")
                s = pd.DataFrame(r["series"], columns=["날짜", "검색 지수"]).set_index("날짜")
                st.line_chart(s, height=150)

# ---------------- ⑤ 경쟁 분석 ----------------
with tabs[4]:
    st.subheader("이 키워드, 내가 들어갈 자리가 있을까?")
    ckw = st.text_input("분석할 키워드", "아이패드 필기앱 추천")
    if st.button("🥊 상위 글 분석", type="primary"):
        res = safe(competition.analyze, ckw)
        if res:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("전체 블로그 문서", f"{res['total_docs']:,}")
            m2.metric("상위 글 평균 나이", f"{res['avg_age_days']}일" if res["avg_age_days"] is not None else "-")
            m3.metric("1년 넘은 글 비율", f"{int(res['old_share'] * 100)}%")
            m4.metric("서로 다른 블로거", res["unique_bloggers"])
            st.markdown(res["verdict"])
            df = pd.DataFrame(res["posts"])
            if not df.empty:
                df = df[["rank", "title", "blogger", "postdate", "age_days", "platform", "link"]]
                df.columns = ["순위", "제목", "블로거", "작성일", "경과일", "플랫폼", "링크"]
                st.dataframe(df, use_container_width=True, hide_index=True)

# ---------------- ⑥ SEO 점검 ----------------
with tabs[5]:
    st.subheader("발행 전 초안 점검")
    c1, c2 = st.columns(2)
    main_kw = c1.text_input("메인 키워드", key="seo_main")
    sub_kw = c2.text_input("서브 키워드 (쉼표)", key="seo_sub")
    title = st.text_input("제목", key="seo_title")
    body = st.text_area("본문 (문단은 빈 줄로 구분)", height=300, key="seo_body")
    images = st.number_input("넣을 사진 수", 0, 100, 0)
    b1, b2 = st.columns(2)
    if b1.button("✅ 점검하기", type="primary") and body:
        res = seo_check.check(title, body, main_kw, sub_kw.split(","), images)
        st.metric("SEO 점수", f"{res['score']} / 100")
        st.dataframe(pd.DataFrame(res["items"]), use_container_width=True, hide_index=True)
        st.caption("블로거들이 흔히 쓰는 경험칙이에요. 네이버 공식 기준은 아니에요.")
    if b2.button("🤖 AI 첨삭") and body:
        with st.spinner("AI가 읽는 중..."):
            text = safe(ai_helper.review_draft, title, body, main_kw)
        if text:
            st.markdown(text)

# ---------------- ⑦ 일일 리포트 ----------------
with tabs[6]:
    st.subheader("순위 + 급상승 키워드 한 번에")
    st.write("매일 자동 실행은 README의 'GitHub Actions' 또는 작업 스케줄러 설정을 보세요.")
    st.write("텔레그램 알림:", "✅ 설정됨" if notify.enabled() else "❌ 미설정 (선택)")
    if st.button("📨 지금 리포트 만들기", type="primary"):
        with st.spinner("만드는 중..."):
            text = safe(report.run)
        if text:
            st.code(text, language=None)
            if notify.enabled() and safe(notify.send, text):
                st.success("텔레그램으로 보냈어요")
