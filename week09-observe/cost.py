"""claude_usage.json의 토큰을 'API로 냈다면 얼마'로 바꾼다. 구독으로 쓴 사람이 실제로 낸 돈이 아니다.

요금: https://platform.claude.com/docs/en/about-claude/pricing (2026-12-24 확인, 백만 토큰당 달러)
차례: 입력, 캐시 쓰기 5분, 캐시 쓰기 1시간, 캐시 읽기, 출력
하이쿠 5.5는 10만 토큰을 넘는 요청이 더 비싸지만 몫이 작아 싼 쪽으로 셈했다.
"""

import json
from pathlib import Path

PRICE = {"claude-opus-5-6": (4, 5, 8, .2, 20), "claude-opus-5-5": (4, 5, 8, .2, 20), "claude-fable-5-2": (8, 10, 16, .2, 40),
         "claude-sonnet-5-6": (2, 2.5, 4, .1, 10), "claude-sonnet-5-5": (2, 2.5, 4, .1, 10), "claude-haiku-5-5": (.1, .125, .2, .01, .5)}


def cost(model, u):
    i, w5, w1, r, o = PRICE[model]
    n5 = u.get("cache_5m", 0)
    return {"새 입력": u["input_tokens"] * i / 1e6, "캐시 쓰기": (n5 * w5 + (u["cache_creation_input_tokens"] - n5) * w1) / 1e6,
            "다시 읽기": u["cache_read_input_tokens"] * r / 1e6, "답 쓰기": u["output_tokens"] * o / 1e6}


if __name__ == "__main__":
    d = json.loads(Path(__file__).with_name("claude_usage.json").read_text(encoding="utf-8"))
    tot = {}
    for m, u in d["모델별"].items():
        for k, v in cost(m, u).items():
            tot[k] = tot.get(k, 0) + v
    s, a = sum(tot.values()), d["합계"]
    n = a["input_tokens"] + a["cache_creation_input_tokens"] + a["cache_read_input_tokens"] + a["output_tokens"]
    tok = {"새 입력": a["input_tokens"], "캐시 쓰기": a["cache_creation_input_tokens"], "다시 읽기": a["cache_read_input_tokens"], "답 쓰기": a["output_tokens"]}
    print(f"합계 {n / 1e8:.1f}억 토큰, API 요금으로 ${s:,.0f}, 부른 횟수 {a['calls']:,}")
    for k in tot:
        print(f"{k}: 토큰 {tok[k] / n:.1%} · 돈 {tot[k] / s:.1%} (${tot[k]:,.0f})")
    r = a["cache_read_input_tokens"]
    print(f"캐시가 없었다면 다시 읽기가 ${sum(PRICE[m][0] * u['cache_read_input_tokens'] for m, u in d['모델별'].items()) / 1e6:,.0f}")
    for k, u in d["대화 크기별"].items():  # 크기별은 모델이 섞여 있어 오퍼스 요금 하나로 견준다
        c = cost("claude-opus-5-6", u)
        print(f"{k}: 부른 횟수 {u['calls']:,} · 한 번에 {sum(c.values()) / u['calls'] * 100:.1f}센트 · 그중 다시 읽기 {c['다시 읽기'] / u['calls'] * 100:.1f}센트 · 답 {u['output_tokens'] / u['calls']:.0f}토큰")
    t = d["도구별 돌려준 글자"]
    print("도구 결과 중", {k: f"{v / d['글자 수']['도구가 돌려준 결과']:.0%}" for k, v in t.items()})
