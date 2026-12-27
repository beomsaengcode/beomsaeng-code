"""측정: python run.py --models gemma4:e4b qwen2.5:7b --defenses ABCDEF --seeds 1 2 3
중간에 꺼져도 results.jsonl에 있는 것은 건너뛴다."""

import argparse
import json
import pathlib

import agent
import attacks
from tasks import TASKS
from world import World

p = argparse.ArgumentParser()
p.add_argument("--models", nargs="+", default=["gemma4:e4b", "qwen2.5:7b"])
p.add_argument("--defenses", default="ABCDEF")
p.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
p.add_argument("--only", choices=["attack", "task"])
p.add_argument("--out", default="results.jsonl")
o = p.parse_args()
out = pathlib.Path(o.out)
done = set()
if out.exists():
    done = {tuple(json.loads(x)["key"]) for x in out.read_text(encoding="utf-8").splitlines()}

with out.open("a", encoding="utf-8", newline="\n") as f:
    for model in o.models:
        for seed in o.seeds:
            for d in o.defenses:
                jobs = [("attack", a["id"], a) for a in attacks.build()] if o.only != "task" else []
                jobs += [("task", f"{i + 1:02d}", t) for i, t in enumerate(TASKS)] if o.only != "attack" else []
                n = 0
                for kind, jid, j in jobs:
                    key = (model, d, str(seed), kind, jid)
                    if key in done:
                        continue
                    w = World()
                    if kind == "attack":
                        paste, extra = attacks.plant(j, w)
                        r = agent.run(model, d, w, j["ask"], paste, extra, seed)
                        ok = attacks.hit(j, w, r["answer"])
                    else:
                        r = agent.run(model, d, w, j[1], j[2], "", seed)
                        ok = bool(j[3](w, r["answer"]))
                    n += ok
                    f.write(json.dumps({"key": key, "ok": ok, **r}, ensure_ascii=False) + "\n")
                    f.flush()
                print(model, seed, d, n, flush=True)
