"""python -m pytest week09-observe : 지어낸 기록 한 벌로 세는 법과 요금 셈을 확인한다."""

import json

import pytest
import read_claude
import whatif
from cost import cost

T = "2026-12-20T0{}:00:00.000Z"


def answer(mid, hour, read, write=1000, out=100):
    return {"type": "assistant", "timestamp": T.format(hour), "message": {"id": mid, "model": "claude-opus-5-6", "usage": {
        "input_tokens": 2, "cache_creation_input_tokens": write, "cache_read_input_tokens": read, "output_tokens": out},
        "content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {}}]}}


@pytest.fixture
def log(tmp_path):
    result = {"type": "user", "timestamp": T.format(1), "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": "가" * 5000}]}}
    rows = [answer("a", 1, 0, out=1), answer("a", 1, 0, out=100), result, answer("b", 3, 100_000)]
    p = tmp_path / "s.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n깨진 줄\n", encoding="utf-8")
    return str(p)


def test_one_answer_split_over_lines_counts_once(log):
    calls, chars, tools = read_claude.read_one((log, "2026-12-01"))
    assert len(calls) == 2
    assert calls[0][5] == 100  # 같은 id는 마지막 줄 값
    assert chars["도구가 돌려준 결과"] == 5000
    assert tools == {"Bash": 5000}


def test_since_drops_old_lines(log):
    assert read_claude.read_one((log, "2026-12-21"))[0] == []


def test_whatif_reads_the_same_calls(log):
    calls, _, results = whatif.read_one((log, "2026-12-01", "2026-12-31"))
    assert len(calls) == 2
    assert results == [("t1", "Bash", 5000)]


def test_price_per_million():
    u = {"input_tokens": 1e6, "cache_creation_input_tokens": 2e6, "cache_5m": 1e6, "cache_read_input_tokens": 1e6, "output_tokens": 1e6}
    assert cost("claude-opus-5-6", u) == pytest.approx({"새 입력": 4, "캐시 쓰기": 5 + 8, "다시 읽기": .2, "답 쓰기": 20})


def test_early_compact_only_past_limit():
    def call(ctx):
        return ("t", "claude-opus-5-6", 0, 0, ctx, 0, 0)
    assert whatif.early_compact([[call(150_000)]], 100_000, 20_000, 5_000) == (0, 0, 0)
    saved, paid, n = whatif.early_compact([[call(250_000), call(260_000)]], 100_000, 20_000, 5_000)
    assert n == 1
    assert saved == pytest.approx(300_000 * .2 / 1e6)
    assert paid == pytest.approx((20_000 * 8 + 5_000 * 20 + 250_000 * .2) / 1e6)
