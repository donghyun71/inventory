"""③ AI 포스팅 도우미 (Claude API): 실제 검색 데이터를 근거로 키워드·제목·목차를 추천한다."""
from __future__ import annotations

import anthropic
from pydantic import BaseModel, Field

from . import config

MODEL = "claude-opus-5-5"
FALLBACK_BETA = "server-side-fallback-2026-07-01"

SYSTEM = """너는 네이버 블로그 SEO에 밝은 콘텐츠 기획자다.
- 키워드 후보 데이터(월간 검색량, 블로그 문서 수, 비율)가 주어지면 반드시 그 안에서 고르고, 근거를 수치로 말한다.
- 메인 키워드는 검색량이 충분하면서 문서 수 대비 비율이 높은 것을 우선한다.
- 서브 키워드는 메인과 같은 검색 의도를 가진 것으로 고른다.
- 제목은 메인 키워드를 앞쪽에 두고 15~40자로, 낚시성 표현은 쓰지 않는다.
- 목차는 실제 독자가 궁금해할 정보(가격, 위치, 비교, 후기, 팁) 위주로 구성한다.
- 한국어로 답한다."""


class Section(BaseModel):
    heading: str = Field(description="소제목")
    points: list[str] = Field(description="이 섹션에 쓸 핵심 내용 2~4개")


class PostPlan(BaseModel):
    main_keyword: str
    main_reason: str = Field(description="메인 키워드를 고른 이유 (수치 근거)")
    sub_keywords: list[str] = Field(description="서브 키워드 3개")
    titles: list[str] = Field(description="제목 후보 3개")
    outline: list[Section] = Field(description="목차 4~7개")
    tags: list[str] = Field(description="태그 10개")
    tips: list[str] = Field(description="이 글을 쓸 때 주의할 점 2~3개")


class AIError(RuntimeError):
    pass


def _client() -> anthropic.Anthropic:
    config.require("ANTHROPIC_API_KEY")
    return anthropic.Anthropic()


def _format_candidates(candidates: list[dict]) -> str:
    if not candidates:
        return "(키워드 데이터 없음 - 일반적인 검색 의도로 추천)"
    lines = ["키워드 | 월간검색량 | 블로그문서수 | 비율"]
    for c in candidates[:25]:
        lines.append(f"{c['keyword']} | {c['total']} | {c.get('docs', '?')} | {c.get('ratio', '?')}")
    return "\n".join(lines)


def plan_post(topic: str, candidates: list[dict], extra: str = "") -> PostPlan:
    prompt = (f"포스팅 주제: {topic}\n"
              f"{'추가 정보: ' + extra if extra else ''}\n\n"
              f"키워드 후보 데이터:\n{_format_candidates(candidates)}\n\n"
              "메인 키워드 1개, 서브 키워드 3개, 제목 후보 3개, 목차, 태그 10개, 주의할 점을 추천해줘.")
    try:
        response = _client().beta.messages.parse(
            model=MODEL,
            max_tokens=16000,
            system=SYSTEM,
            output_config={"effort": "medium"},
            betas=[FALLBACK_BETA],
            fallbacks="default",
            messages=[{"role": "user", "content": prompt}],
            output_format=PostPlan,
        )
    except anthropic.AuthenticationError as e:
        raise AIError("Claude API 키가 올바르지 않아요.") from e
    except anthropic.RateLimitError as e:
        raise AIError("요청이 많아요. 잠시 후 다시 시도하세요.") from e
    except anthropic.APIStatusError as e:
        raise AIError(f"Claude API 오류 ({e.status_code}): {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise AIError("Claude API에 연결할 수 없어요. 네트워크를 확인하세요.") from e
    if response.stop_reason == "refusal" or response.parsed_output is None:
        raise AIError("AI가 이 요청에 답하지 않았어요. 주제를 바꿔 다시 시도하세요.")
    return response.parsed_output


def review_draft(title: str, body: str, main_kw: str) -> str:
    """초안 첨삭: 검색 노출과 가독성 관점의 개선점을 짧게."""
    prompt = (f"메인 키워드: {main_kw}\n제목: {title}\n\n본문:\n{body}\n\n"
              "이 네이버 블로그 초안을 검색 노출과 읽기 쉬움 관점에서 첨삭해줘. "
              "좋은 점 2개, 고칠 점 3~5개(구체적인 수정 문장 예시 포함), 개선한 제목 1개를 마크다운으로.")
    try:
        response = _client().beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=SYSTEM,
            output_config={"effort": "medium"},
            betas=[FALLBACK_BETA],
            fallbacks="default",
            messages=[{"role": "user", "content": prompt}],
        )
    except anthropic.APIStatusError as e:
        raise AIError(f"Claude API 오류 ({e.status_code}): {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise AIError("Claude API에 연결할 수 없어요.") from e
    if response.stop_reason == "refusal":
        raise AIError("AI가 이 요청에 답하지 않았어요.")
    return "".join(b.text for b in response.content if b.type == "text")
