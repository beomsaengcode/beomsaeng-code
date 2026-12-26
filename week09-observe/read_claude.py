"""클로드 코드가 내 PC에 남긴 기록(jsonl)에서 토큰이 어디로 가는지 센다.

대화 내용은 읽어서 글자 수만 세고, 어디에도 저장하지 않는다. 폴더 이름과 세션 이름도 남기지 않는다.
쓰는 법: python read_claude.py [--days 14] [--root ~/.claude/projects]
결과: claude_usage.json (합계 숫자만)
"""

import argparse
import json
import statistics as st
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

KEYS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def size(x):
    return len(x) if isinstance(x, str) else len(json.dumps(x, ensure_ascii=False)) if x is not None else 0


def read_one(job):
    path, since = job
    calls, chars, tools, names = {}, Counter(), Counter(), {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if d.get("type") not in ("assistant", "user") or d.get("timestamp", "") < since:
                continue
            m = d.get("message") or {}
            body = m.get("content")
            if d["type"] == "assistant":
                u = m.get("usage")
                # 답 하나가 여러 줄로 나뉘어 적히므로 message.id로 한 번만 센다 (마지막 줄이 끝난 값)
                if u and m.get("model", "").startswith("claude"):
                    c5 = (u.get("cache_creation") or {}).get("ephemeral_5m_input_tokens", 0)
                    calls[m.get("id")] = (d["timestamp"], m["model"], *[u.get(k) or 0 for k in KEYS], c5)
                for b in body if isinstance(body, list) else []:
                    if b.get("type") == "tool_use":
                        names[b.get("id")] = b.get("name", "?")
                        chars["도구 부르는 글"] += size(b.get("input"))
                    elif b.get("type") == "text":
                        chars["모델이 한 말"] += size(b.get("text"))
            else:
                for b in body if isinstance(body, list) else [{"type": "text", "text": body}]:
                    if b.get("type") == "tool_result":
                        # 그림은 글자 수로 셀 수 없어 따로 개수만
                        c = b.get("content")
                        img = [x for x in c if isinstance(x, dict) and x.get("type") == "image"] if isinstance(c, list) else []
                        n = size([x for x in c if x not in img]) if isinstance(c, list) else size(c)
                        chars["도구가 돌려준 결과"] += n
                        chars["그림 장수"] += len(img)
                        name = names.get(b.get("tool_use_id"), "?")
                        tools["다른 도구" if name.startswith("mcp__") or name == "?" else name] += n
                    elif b.get("type") == "text":
                        chars["사람이 쓴 말과 안내문"] += size(b.get("text"))
    return sorted(calls.values()), chars, tools


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--root", default=str(Path.home() / ".claude" / "projects"))
    a = ap.parse_args()
    now = datetime.now(UTC)
    start = now - timedelta(days=a.days)
    files = [p for p in Path(a.root).rglob("*.jsonl") if p.stat().st_mtime > start.timestamp()]
    jobs = [(str(p), start.strftime("%Y-%m-%dT%H:%M:%S")) for p in files]
    with ProcessPoolExecutor(4) as ex:
        res = [r for r in ex.map(read_one, jobs, chunksize=8) if r[0]]
    chars, tools, models, band = Counter(), Counter(), defaultdict(Counter), defaultdict(Counter)
    seen, tot, gaps = set(), Counter(), Counter()
    ctx_all, by_session = [], []
    for calls, c, t in res:
        chars.update(c)
        tools.update(t)
        s, prev = Counter(), None
        for call in calls:
            if call in seen:  # 이어받은 세션에 같은 기록이 복사된 경우
                continue
            seen.add(call)
            ts, model, *v, c5 = call
            ctx = v[0] + v[1] + v[2]
            ctx_all.append(ctx)
            row = Counter(dict(zip(KEYS, v, strict=True)), calls=1, cache_5m=c5)
            tot.update(row)
            models[model].update(row)
            band["20만 넘음" if ctx > 200_000 else "10만~20만" if ctx > 100_000 else "10만 아래"].update(row)
            s.update(row)
            when = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            if prev and (when - prev).total_seconds() > 3600 and v[1] > 50_000:
                gaps.update({"번": 1, "다시 쓴 토큰": v[1]})
            prev = when
        by_session.append(sum(s[k] for k in KEYS))
    by_session.sort(reverse=True)
    out = {"언제": now.astimezone().strftime("%Y-%m-%d %H:%M"), "며칠": a.days, "세션": len(res), "합계": dict(tot),
           "한 번 부를 때 읽는 양 중앙값": st.median(ctx_all), "가장 큰 한 번": max(ctx_all),
           "대화 크기별": {k: dict(v) for k, v in band.items()}, "모델별": {k: dict(v) for k, v in models.items()},
           "글자 수": dict(chars), "도구별 돌려준 글자": dict(tools.most_common(10)),
           "1시간 넘게 쉬고 다시 쓴 것": dict(gaps), "큰 세션 5개 몫": sum(by_session[:5]) / sum(by_session)}
    Path(__file__).with_name("claude_usage.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
