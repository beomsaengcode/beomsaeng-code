"""떨어지는 벽돌 피하기: 가로 7칸, 맨 아래 줄의 AI가 왼쪽·그대로·오른쪽 중 하나를 고른다.

벽돌 줄은 한 줄 걸러 하나씩 내려온다. 줄마다 벽돌 1~3개, 시작 칸에서 계속 피할 길이 있는 줄만 만든다
(한 번도 안 틀리면 끝없이 버틸 수 있다).
"""

import numpy as np

W = 7  # 가로 칸 수
VIEW = 10  # 화면에 보이는 줄 수 (AI 줄 포함)
START_X = 3
FULL = (1 << W) - 1
ACTIONS = (0, -1, 1)  # 그대로, 왼쪽, 오른쪽
N_STATES = W * 2 * 128 * 128


def spread(mask: int) -> int:
    """한 칸씩 움직여 갈 수 있는 칸들."""
    return (mask | (mask << 1) | (mask >> 1)) & FULL


class Game:
    def __init__(self, seed: int, bricks: tuple[int, int] = (1, 3)):
        self.rng = np.random.default_rng(seed)
        self.bricks = bricks  # 줄마다 벽돌 몇 개 (최소, 최대)
        self.rows = [0, 0]  # rows[t] = 시각 t에 AI 줄에 닿는 벽돌 (비트 하나 = 칸 하나)
        self.can = 1 << START_X  # 시각 len(rows)-1 에 살아 있을 수 있는 칸들
        self.can = spread(self.can)
        self.t = 0
        self.x = START_X
        self.dodged = 0

    def _row(self, t: int) -> int:
        while len(self.rows) <= t:
            n = len(self.rows)
            reach = spread(self.can)
            if n % 2:  # 홀수 시각은 빈 줄
                mask = 0
            else:
                while True:
                    k = int(self.rng.integers(self.bricks[0], self.bricks[1] + 1))
                    cols = self.rng.choice(W, size=k, replace=False)
                    mask = int(sum(1 << int(c) for c in cols))
                    if reach & ~mask:
                        break
            self.rows.append(mask)
            self.can = reach & ~mask
        return self.rows[t]

    def state(self) -> int:
        t = self.t
        if (t + 1) % 2 == 0:  # 바로 다음 줄이 벽돌 줄
            p, a, b = 1, self._row(t + 1), self._row(t + 3)
        else:
            p, a, b = 0, self._row(t + 2), self._row(t + 4)
        return ((self.x * 2 + p) * 128 + a) * 128 + b

    def step(self, action: int) -> bool:
        """한 칸 내려온다. 벽돌에 닿으면 True(끝)."""
        self.x = min(W - 1, max(0, self.x + ACTIONS[action]))
        self.t += 1
        row = self._row(self.t)
        if row >> self.x & 1:
            return True
        if row:
            self.dodged += 1
        return False
