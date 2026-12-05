# 📈 블로그 성장 툴킷

네이버 **공식 API**만 써서 내 블로그의 *진짜* 검색 유입을 늘리는 도구 모음입니다.
가짜 방문·체류·반응을 만들지 않습니다.

| 탭 | 기능 | 쓰는 API |
|---|---|---|
| ① 키워드 발굴 | 시드 키워드 → 연관 키워드, 월간 검색량, 블로그 문서 수, **검색÷문서 비율**로 황금 키워드 찾기 | 검색광고 + 검색 |
| ② 순위 추적 | 추적 키워드에서 내 글이 몇 위인지 매일 기록, 변화 그래프 | 검색 |
| ③ AI 포스팅 | 주제 → 실제 검색 데이터 근거로 메인 1 + 서브 3 키워드, 제목 3개, 목차, 태그 | 검색광고 + 검색 + Claude |
| ④ 트렌드 | 관심 키워드 중 최근 7일 검색이 이전 4주보다 급상승한 것 | 데이터랩 |
| ⑤ 경쟁 분석 ➕ | 상위 10개 글의 작성 시기·블로거 분석 → "들어갈 자리가 있는지" 판정 | 검색 |
| ⑥ SEO 점검 ➕ | 발행 전 초안 점수(제목·키워드 위치·분량·반복·사진) + AI 첨삭 | Claude |
| ⑦ 일일 리포트 ➕ | 순위 변화 + 급상승 키워드를 매일 텔레그램으로 | 위 전부 |

## 1. API 키 발급 (모두 무료, Claude만 사용량 과금)

1. **네이버 검색광고 API** – [searchad.naver.com](https://searchad.naver.com) 가입(광고비 충전 불필요) → 도구 → API 사용 관리 → 액세스라이선스·비밀키·CUSTOMER_ID
2. **네이버 개발자센터** – [developers.naver.com](https://developers.naver.com/apps) → 애플리케이션 등록 → 사용 API에 **검색**, **데이터랩(검색어트렌드)** 추가 → Client ID/Secret
3. **Claude API** – [platform.claude.com](https://platform.claude.com) → API 키 (③ AI 포스팅, ⑥ AI 첨삭에만 필요)
4. (선택) **텔레그램** – @BotFather로 봇 만들고 토큰, 봇에게 말 건 뒤 `https://api.telegram.org/bot<토큰>/getUpdates`에서 chat id 확인

## 2. 실행

### PC에서
```bash
pip install -r requirements.txt
cp .env.example .env      # 키 입력
streamlit run app.py      # 브라우저가 열림
```

### 폰에서도 쓰기 (무료 호스팅)
1. 이 폴더를 GitHub **비공개 저장소**로 올림
2. [share.streamlit.io](https://share.streamlit.io) → 저장소 연결 → `app.py` 선택
3. App settings → Secrets에 `.streamlit/secrets.toml.example` 형식으로 키 입력
4. 앱 설정에서 접근 권한을 본인 이메일로 제한 권장

### 매일 자동 리포트
- 별도 저장소라면 `.github/workflows/daily.yml`이 매일 오전 8시 17분 자동 실행됩니다.
  저장소 Settings → Secrets and variables → Actions에 키를 등록하세요.
- PC에서는 `python daily_job.py`를 작업 스케줄러(Windows)·cron(Mac)에 등록하면 됩니다.

## 3. 알아둘 점
- **순위**는 검색 API(블로그 탭 정확도순) 기준이라 실제 통합검색 화면과 조금 다를 수 있어요. 추세 확인용입니다.
- **등급·SEO 점수 기준**은 블로거들이 흔히 쓰는 경험칙이며 네이버 공식 기준이 아닙니다.
- 데이터랩 지수는 키워드별 *상대값*이라 성장률(최근/이전)로만 비교합니다.
- 일일 호출 한도: 검색 25,000회, 데이터랩 1,000회 → 개인 사용엔 충분합니다.
- 비용: 네이버 API 무료, Claude는 기획 1회 대략 100~200원 (Claude Opus 5.5 기준, 글 길이에 따라 다름).

## 테스트
```bash
pip install pytest && python -m pytest -q
```
