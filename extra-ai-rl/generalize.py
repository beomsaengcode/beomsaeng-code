"""10만 판 연습한 AI한테 처음 보는 규칙(벽돌이 더 많은 판)을 줬을 때 실력을 잰다.

AI 셋을 같은 방법(train.py와 같은 표 방식 Q-러닝, 같은 숫자)으로 10만 판씩 연습시킨다.
  - 원래 판만: 줄마다 벽돌 1~3개 (train.py와 같은 판)
  - 어려운 판만: 줄마다 벽돌 4~5개
  - 섞어서: 판마다 반반
그리고 시험 판 두 종류(원래 판 100개, 어려운 판 100개)에서 잰다. 시험 판은 연습 판과 씨앗이 겹치지 않는다.

python generalize.py                 # 10만 판 x 3 (이 PC에서 몇 분)
python generalize.py --games 3000 --out-dir test
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
from game import ACTIONS, N_STATES, VIEW, Game
from train import ALPHA, EPS, EVAL_CAP, EVAL_SEEDS, GAMMA, REPLAY_CAP, REPLAY_SEEDS, TRAIN_CAP

EASY = (1, 3)
HARD = (4, 5)
TRAINS = {"easy": [EASY], "hard": [HARD], "mixed": [EASY, HARD]}
TESTS = {"easy": EASY, "hard": HARD}


def train(kinds: list[tuple[int, int]], games: int, seed: int) -> tuple[np.ndarray, np.ndarray, float]:
    rng = np.random.default_rng(seed)
    q = np.zeros((N_STATES, len(ACTIONS)))
    seen = np.zeros(N_STATES, dtype=bool)  # 연습 때 한 번이라도 본 화면
    t0 = time.perf_counter()
    for ep in range(games):
        g = Game(int(rng.integers(1 << 30)), kinds[ep % len(kinds)])
        s = g.state()
        while g.t < TRAIN_CAP:
            seen[s] = True
            a = int(rng.integers(3)) if rng.random() < EPS else int(np.argmax(q[s]))
            if g.step(a):
                q[s, a] += ALPHA * (-1.0 - q[s, a])
                break
            s2 = g.state()
            q[s, a] += ALPHA * (GAMMA * q[s2].max() - q[s, a])
            s = s2
    return q, seen, time.perf_counter() - t0


def play(
    q: np.ndarray, seen: np.ndarray, seed: int, bricks: tuple[int, int], cap: int, log: bool = False
) -> dict:
    """탐색 없이 한 판. unseen = 연습 때 한 번도 못 본 화면에서 고른 걸음 수."""
    g = Game(seed, bricks)
    xs, unseen, crashed = [g.x], 0, False
    while g.t < cap:
        s = g.state()
        unseen += not seen[s]
        crashed = g.step(int(np.argmax(q[s])))
        xs.append(g.x)
        if crashed:
            break
    out = {"steps": g.t, "dodged": g.dodged, "crashed": crashed, "unseen": unseen}
    if log:
        out["seed"] = seed
        out["x"] = xs
        out["rows"] = [g._row(t) for t in range(len(xs) + VIEW)]
    return out


def evaluate(q: np.ndarray, seen: np.ndarray, bricks: tuple[int, int]) -> dict:
    games = [play(q, seen, s, bricks, EVAL_CAP) for s in EVAL_SEEDS]
    steps = sum(r["steps"] for r in games)
    return {
        "mean_steps": round(float(np.mean([r["steps"] for r in games])), 1),
        "mean_dodged": round(float(np.mean([r["dodged"] for r in games])), 1),
        "clear": sum(not r["crashed"] for r in games),
        "unseen_rate": round(sum(r["unseen"] for r in games) / steps, 3),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=100_000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out-dir", default=".")
    args = ap.parse_args()

    results, replays = [], {}
    for name, kinds in TRAINS.items():
        q, seen, sec = train(kinds, args.games, args.seed)
        r = {"train": name, "games": args.games, "train_sec": round(sec, 1), "seen_states": int(seen.sum())}
        for tname, bricks in TESTS.items():
            r[tname] = evaluate(q, seen, bricks)
            replays[f"{name}/{tname}"] = [
                play(q, seen, s, bricks, REPLAY_CAP, log=True) for s in REPLAY_SEEDS
            ]
        results.append(r)
        print(r, flush=True)

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    meta = {"bricks": {"easy": EASY, "hard": HARD}, "eval_games": len(EVAL_SEEDS), "eval_cap": EVAL_CAP}
    (out / "generalize.json").write_text(
        json.dumps({**meta, "results": results}, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    (out / "replays_generalize.json").write_text(
        json.dumps({**meta, "replays": replays}, separators=(",", ":")), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
