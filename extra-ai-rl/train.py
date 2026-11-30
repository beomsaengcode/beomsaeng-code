"""표 방식 Q-러닝으로 벽돌 피하기를 10만 판 연습시키고, 1판·100판·1천 판·1만 판·10만 판 시점의 실력을 잰다.

python train.py            # 10만 판 (이 PC에서 몇 분)
python train.py --games 2000 --out-dir test   # 빨리 확인
"""

import argparse
import json
import platform
import time
from pathlib import Path

import numpy as np
from game import ACTIONS, N_STATES, START_X, VIEW, Game, W

ALPHA = 0.2  # 배우는 속도
GAMMA = 0.95  # 앞일을 얼마나 볼지
EPS = 0.1  # 연습 중 아무거나 눌러 보는 비율
TRAIN_CAP = 300  # 연습 한 판 최대 걸음
EVAL_CAP = 1000  # 시험 한 판 최대 걸음
EVAL_SEEDS = range(1000, 1100)  # 시험 판 100개, 모든 단계가 같은 판
REPLAY_SEEDS = range(1000, 1020)  # 화면에 다시 틀 판 20개 (시험 판 앞쪽 20개와 같음)
REPLAY_CAP = 400


def play(q: np.ndarray, seed: int, cap: int, log: bool = False) -> dict:
    """연습 없이(탐색 0) 한 판. 점수가 같으면 '그대로'가 먼저다."""
    g = Game(seed)
    xs = [g.x]
    crashed = False
    while g.t < cap:
        a = int(np.argmax(q[g.state()]))
        if g.step(a):
            crashed = True
            xs.append(g.x)
            break
        xs.append(g.x)
    out = {"steps": g.t if crashed else cap, "dodged": g.dodged, "crashed": crashed}
    if log:
        out["seed"] = seed
        out["x"] = xs
        out["rows"] = [g._row(t) for t in range(len(xs) + VIEW)]
    return out


def evaluate(q: np.ndarray) -> dict:
    games = [play(q, s, EVAL_CAP) for s in EVAL_SEEDS]
    steps = np.array([r["steps"] for r in games])
    dodged = np.array([r["dodged"] for r in games])
    return {
        "eval_games": len(games),
        "mean_steps": round(float(steps.mean()), 1),
        "median_steps": float(np.median(steps)),
        "mean_dodged": round(float(dodged.mean()), 1),
        "clear_rate": round(float(np.mean([not r["crashed"] for r in games])), 2),
        "visited_states": int(np.count_nonzero(np.abs(q).sum(axis=1))),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=100_000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out-dir", default=".")
    args = ap.parse_args()
    marks = [m for m in (1, 100, 1_000, 10_000, 100_000) if m <= args.games]

    rng = np.random.default_rng(args.seed)
    q = np.zeros((N_STATES, len(ACTIONS)))
    snaps, results = {}, []
    train_sec = 0.0
    total_steps = 0
    for ep in range(1, args.games + 1):
        t0 = time.perf_counter()
        g = Game(int(rng.integers(1 << 30)))  # 연습 판은 시험 판과 겹치지 않게 다른 씨앗
        s = g.state()
        while g.t < TRAIN_CAP:
            a = int(rng.integers(3)) if rng.random() < EPS else int(np.argmax(q[s]))
            dead = g.step(a)
            if dead:
                q[s, a] += ALPHA * (-1.0 - q[s, a])
                break
            s2 = g.state()
            q[s, a] += ALPHA * (GAMMA * q[s2].max() - q[s, a])
            s = s2
        total_steps += g.t
        train_sec += time.perf_counter() - t0
        if ep in marks:
            r = {"games": ep, "train_sec": round(train_sec, 2), "train_steps": total_steps, **evaluate(q)}
            results.append(r)
            snaps[ep] = q.copy()
            print(r, flush=True)

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    meta = {
        "game": {"width": W, "view_rows": VIEW, "start_x": START_X, "actions": ["stay", "left", "right"]},
        "params": {"alpha": ALPHA, "gamma": GAMMA, "eps": EPS, "train_cap": TRAIN_CAP, "eval_cap": EVAL_CAP},
        "machine": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "cpu": platform.processor(),
        },
    }
    (out / "result.json").write_text(
        json.dumps({**meta, "results": results}, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    replays = {str(ep): [play(snaps[ep], s, REPLAY_CAP, log=True) for s in REPLAY_SEEDS] for ep in marks}
    (out / "replays.json").write_text(
        json.dumps({**meta, "replays": replays}, separators=(",", ":")), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
