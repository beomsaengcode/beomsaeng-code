"""코딩테스트 10문제: 문제 글, 함수 모양, 숨은 테스트, 정답 풀이.

문제는 직접 썼다 (프로그래머스 · 리트코드 · 백준에서 가져오지 않음).
쉬움 3 (문자열 · 배열), 보통 4 (해시맵 · 투 포인터 · 격자 BFS · DP), 어려움 3 (최단 경로 · 구간 그리디 · 큰 입력 DP).

테스트 종류: "sample" 문제에 보여 준 예 / "edge" 빈 입력 · 경계 · 함정 / "big" 시간 제한을 보는 큰 입력.
정답은 아래 정답 풀이(함수 이름이 문제와 같음)로 계산한다. 정답 풀이가 맞는지는 python tasks.py --check 로
작은 무작위 입력에서 느린 풀이와 비교해 본다.

쓰는 법: python tasks.py --check
"""

import argparse
import itertools
import random
import re
from functools import cache

LIMIT_SEC = 2.0
MOD = 1_000_000_007


# ---------------- 정답 풀이 (solve.py --reference 가 이 코드를 그대로 채점기에 넣는다) ----------------


def compress_runs(s):
    out, i = [], 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] == s[i]:
            j += 1
        out.append(f"{j - i}{s[i]}" if j - i >= 3 else s[i] * (j - i))
        i = j
    return "".join(out)


def biggest_rise_day(temps):
    best, day = 0, -1
    for i in range(1, len(temps)):
        if temps[i] - temps[i - 1] > best:
            best, day = temps[i] - temps[i - 1], i
    return day


def valid_ticket(code):
    if len(code) != 10:
        return False
    upper, digits = "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "0123456789"
    if code[0] not in upper or code[1] not in upper:
        return False
    if any(c not in digits for c in code[2:]):
        return False
    d = [int(c) for c in code[2:9]]
    total = sum(x if k % 2 == 0 else 2 * x for k, x in enumerate(d))
    return total % 10 == int(code[9])


def longest_tie(s):
    first, diff, best = {0: -1}, 0, 0
    for i, c in enumerate(s):
        diff += 1 if c == "R" else -1
        if diff in first:
            best = max(best, i - first[diff])
        else:
            first[diff] = i
    return best


def count_affordable_pairs(prices, budget):
    p = sorted(prices)
    lo, hi, count = 0, len(p) - 1, 0
    while lo < hi:
        if p[lo] + p[hi] <= budget:
            count += hi - lo
            lo += 1
        else:
            hi -= 1
    return count


def nearest_exit(grid):
    from collections import deque

    rows, cols = len(grid), len(grid[0])
    start = next((r, c) for r in range(rows) for c in range(cols) if grid[r][c] == "S")
    dist = {start: 0}
    q = deque([start])
    while q:
        r, c = q.popleft()
        if grid[r][c] == "E":
            return dist[(r, c)]
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#" and (nr, nc) not in dist:
                dist[(nr, nc)] = dist[(r, c)] + 1
                q.append((nr, nc))
    return -1


def count_stair_ways(n, broken):
    bad = set(broken)
    f = [0] * (n + 1)
    f[0] = 1
    for i in range(1, n + 1):
        if i in bad:
            continue
        f[i] = (f[i - 1] + (f[i - 2] if i >= 2 else 0) + (f[i - 3] if i >= 3 else 0)) % 1_000_000_007
    return f[n]


def cheapest_route(n, roads, start, end):
    import heapq

    adj = [[] for _ in range(n)]
    for a, b, cost in roads:
        adj[a].append((b, cost))
        adj[b].append((a, cost))
    inf = float("inf")
    dist = [[inf, inf] for _ in range(n)]  # [쿠폰 안 씀, 씀]
    dist[start][0] = 0
    heap = [(0, start, 0)]
    while heap:
        d, u, used = heapq.heappop(heap)
        if d > dist[u][used]:
            continue
        if u == end:
            return d
        for v, cost in adj[u]:
            if d + cost < dist[v][used]:
                dist[v][used] = d + cost
                heapq.heappush(heap, (d + cost, v, used))
            if not used and d + cost // 2 < dist[v][1]:
                dist[v][1] = d + cost // 2
                heapq.heappush(heap, (d + cost // 2, v, 1))
    return -1


def assign_rooms(meetings):
    import heapq

    order = sorted(range(len(meetings)), key=lambda i: (meetings[i][0], i))
    free, busy, made = [], [], 0  # free: 빈 방 번호, busy: (끝 시각, 방 번호)
    room = [0] * len(meetings)
    for i in order:
        s, e = meetings[i]
        while busy and busy[0][0] <= s:
            heapq.heappush(free, heapq.heappop(busy)[1])
        if free:
            r = heapq.heappop(free)
        else:
            made += 1
            r = made
        room[i] = r
        heapq.heappush(busy, (e, r))
    return room


def max_stack(boxes):
    from bisect import bisect_right

    tails = []
    for _, h in sorted(boxes):
        k = bisect_right(tails, h)
        if k == len(tails):
            tails.append(h)
        else:
            tails[k] = h
    return len(tails)


# ---------------- 느린 풀이 (정답 풀이 확인용, 작은 입력만) ----------------


def _slow_compress(s):
    return "".join(f"{len(g)}{k}" if len(g) >= 3 else "".join(g) for k, g in ((k, list(g)) for k, g in itertools.groupby(s)))


def _slow_rise(t):
    rises = [(t[i] - t[i - 1], -i) for i in range(1, len(t)) if t[i] > t[i - 1]]
    return -max(rises)[1] if rises else -1


def _slow_ticket(c):
    if not re.fullmatch(r"[A-Z]{2}[0-9]{8}", c, flags=re.ASCII):
        return False
    d = [int(x) for x in c[2:9]]
    return (d[0] + d[2] + d[4] + d[6] + 2 * (d[1] + d[3] + d[5])) % 10 == int(c[9])


def _slow_tie(s):
    return max([j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1)
                if s[i:j].count("R") == s[i:j].count("B")], default=0)


def _slow_pairs(p, b):
    return sum(p[i] + p[j] <= b for i in range(len(p)) for j in range(i + 1, len(p)))


def _slow_exit(grid):
    rows, cols = len(grid), len(grid[0])
    inf = 10**9
    d = {(r, c): (0 if grid[r][c] == "S" else inf) for r in range(rows) for c in range(cols) if grid[r][c] != "#"}
    for _ in range(rows * cols):
        for (r, c), v in list(d.items()):
            for nb in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if nb in d and d[nb] + 1 < v:
                    v = d[(r, c)] = d[nb] + 1
    ends = [v for (r, c), v in d.items() if grid[r][c] == "E" and v < inf]
    return min(ends) if ends else -1


def _slow_stairs(n, broken):
    bad = set(broken)

    @cache
    def go(i):
        if i == n:
            return 1
        return sum(go(i + k) for k in (1, 2, 3) if i + k <= n and i + k not in bad)

    return go(0) % MOD


def _slow_route(n, roads, start, end):
    best = -1
    for k in range(-1, len(roads)):  # k번째 도로에만 쿠폰 (-1 = 안 씀)
        inf = float("inf")
        d = [[inf] * n for _ in range(n)]
        for i in range(n):
            d[i][i] = 0
        for j, (a, b, c) in enumerate(roads):
            c = c // 2 if j == k else c
            d[a][b] = d[b][a] = min(d[a][b], c)
        for m in range(n):
            for i in range(n):
                for j in range(n):
                    d[i][j] = min(d[i][j], d[i][m] + d[m][j])
        if d[start][end] < inf and (best < 0 or d[start][end] < best):
            best = d[start][end]
    return best


def _slow_rooms(meetings):
    ends, room = [], [0] * len(meetings)  # ends[r] = r+1번 방이 비는 시각
    for i in sorted(range(len(meetings)), key=lambda i: (meetings[i][0], i)):
        s, e = meetings[i]
        r = next((r for r in range(len(ends)) if ends[r] <= s), len(ends))
        if r == len(ends):
            ends.append(0)
        ends[r], room[i] = e, r + 1
    return room


def _slow_stack(boxes):
    best = 0
    for mask in range(1 << len(boxes)):
        pick = sorted(b for i, b in enumerate(boxes) if mask >> i & 1)
        if all(pick[i][1] <= pick[i + 1][1] for i in range(len(pick) - 1)):
            best = max(best, len(pick))
    return best


# ---------------- 큰 입력 만들기 (늘 같은 값이 나오게 seed 고정) ----------------


def _rng(seed):
    return random.Random(seed)


def _big_runs(seed, n):
    r, out, size = _rng(seed), [], 0
    while size < n:
        k = min(r.choice([1, 1, 2, 3, 5, 12]), n - size)
        out.append(r.choice("abcdefghijklmnopqrstuvwxyz") * k)
        size += k
    return "".join(out)


def _open_maze(seed, size, wall):
    r = _rng(seed)
    g = [["#" if r.random() < wall else "." for _ in range(size)] for _ in range(size)]
    for i in range(size):  # 가장자리 길은 늘 열어 둔다 (출구까지 길이 있게)
        g[0][i] = g[i][0] = g[size - 1][i] = g[i][size - 1] = "."
    g[0][0], g[size - 1][size - 1] = "S", "E"
    g[size // 2][size // 2] = "E"
    return ["".join(row) for row in g]


def _snake_maze(size):
    """한 줄 걸러 벽, 벽 틈이 왼쪽 · 오른쪽 번갈아: 길이 약 size*size/2 인 외길."""
    g = []
    for r in range(size):
        if r % 2 == 0:
            g.append(["."] * size)
        else:
            row = ["#"] * size
            row[size - 1 if r % 4 == 1 else 0] = "."
            g.append(row)
    g[0][0] = "S"
    g[size - 1][size - 1 if (size - 1) % 4 == 0 else 0] = "E"
    return ["".join(row) for row in g]


def _big_roads(seed, n, m):
    r = _rng(seed)
    roads = [[i, r.randrange(i), r.randint(1, 10**6)] for i in range(1, n)]  # 먼저 이어진 나무
    roads += [[r.randrange(n), r.randrange(n), r.randint(1, 10**6)] for _ in range(m - len(roads))]
    r.shuffle(roads)
    return roads


def _big_meetings(seed, n, span):
    r = _rng(seed)
    out = []
    for _ in range(n):
        s = r.randrange(span)
        out.append([s, s + r.randint(1, span // 50)])
    return out


def _big_boxes(seed, n):
    r = _rng(seed)
    return [[r.randint(1, 10**9), r.randint(1, 10**9)] for _ in range(n)]


# ---------------- 문제 10개 ----------------

def _t(kind, note, *args):
    return {"kind": kind, "note": note, "args": list(args)}


TASKS = [
    {
        "id": "e1_compress", "name": "같은 글자 줄이기", "level": "쉬움", "func": "compress_runs",
        "signature": "def compress_runs(s: str) -> str:",
        "statement": (
            "영어 소문자로만 된 문자열 s가 있습니다. 같은 글자가 3번 이상 이어지면 '개수+글자'로 줄이고, "
            "1번이나 2번 이어지면 그대로 둡니다. 줄인 문자열을 돌려주세요.\n\n"
            "제한: 0 <= len(s) <= 1,000,000\n\n"
            "예 1: s = \"aaabcc\" -> \"3abcc\"\n"
            "예 2: s = \"zzzzzzzzzzzzk\" -> \"12zk\""
        ),
        "tests": lambda: [
            _t("sample", "예 1", "aaabcc"), _t("sample", "예 2", "z" * 12 + "k"),
            _t("edge", "빈 문자열", ""), _t("edge", "한 글자", "a"), _t("edge", "두 번은 그대로", "aa"),
            _t("edge", "끝에 붙은 묶음", "abccc"), _t("edge", "10개 이상 두 자리 수", "b" * 10 + "cc" + "d" * 105),
            _t("edge", "번갈아", "abababab"),
            _t("big", "100만 글자 섞임", _big_runs(11, 1_000_000)),
            _t("big", "같은 글자 100만 개", "a" * 1_000_000),
        ],
        "slow": _slow_compress,
        "rand": lambda r: ["".join(r.choice("ab") for _ in range(r.randint(0, 12)))],
    },
    {
        "id": "e2_rise", "name": "가장 많이 오른 날", "level": "쉬움", "func": "biggest_rise_day",
        "signature": "def biggest_rise_day(temps: list[int]) -> int:",
        "statement": (
            "temps[i]는 i번째 날(0부터)의 기온입니다. 전날보다 오른 폭 temps[i] - temps[i-1]이 가장 큰 날 i를 "
            "돌려주세요. 오른 폭이 같으면 더 이른 날을 돌려줍니다. 전날보다 오른 날(폭이 0보다 큰 날)이 하나도 "
            "없으면 -1을 돌려줍니다.\n\n"
            "제한: 0 <= len(temps) <= 200,000, -50 <= temps[i] <= 50\n\n"
            "예 1: temps = [3, 5, 4, 8, 9] -> 3\n"
            "예 2: temps = [5, 5, 2] -> -1"
        ),
        "tests": lambda: [
            _t("sample", "예 1", [3, 5, 4, 8, 9]), _t("sample", "예 2", [5, 5, 2]),
            _t("edge", "빈 배열", []), _t("edge", "하루뿐", [7]), _t("edge", "같은 기온만", [1, 1, 1]),
            _t("edge", "폭이 같으면 이른 날", [1, 3, 1, 3]), _t("edge", "영하", [-10, -3, -8, -1]),
            _t("edge", "첫날 다음이 답", [0, 50, -50, 0]),
            _t("big", "20만 일 무작위", [_rng(21).randint(-50, 50) for _ in range(200_000)]),
            _t("big", "20만 일 계속 내림", [50 - i // 2000 for i in range(200_000)]),
        ],
        "slow": _slow_rise,
        "rand": lambda r: [[r.randint(-3, 3) for _ in range(r.randint(0, 8))]],
    },
    {
        "id": "e3_ticket", "name": "기차표 번호 검사", "level": "쉬움", "func": "valid_ticket",
        "signature": "def valid_ticket(code: str) -> bool:",
        "statement": (
            "기차표 번호 code가 규칙에 맞으면 True, 아니면 False를 돌려주세요.\n"
            "1. 길이는 정확히 10글자입니다.\n"
            "2. 1~2번째 글자는 영어 대문자 A~Z입니다.\n"
            "3. 3~10번째 글자는 숫자 0~9입니다. (A~Z, 0~9는 아스키 글자만 인정합니다.)\n"
            "4. 3~9번째 숫자 7개 중 홀수 번째(1, 3, 5, 7번째)는 그대로, 짝수 번째(2, 4, 6번째)는 2배 해서 모두 "
            "더한 값을 10으로 나눈 나머지가 10번째 숫자와 같아야 합니다.\n\n"
            "제한: 0 <= len(code) <= 1,000,000, code에는 아무 유니코드 글자나 올 수 있습니다.\n\n"
            "예 1: code = \"KR12345670\" -> True (1+3+5+7 + 2*(2+4+6) = 40, 40 % 10 = 0)\n"
            "예 2: code = \"KR12345671\" -> False"
        ),
        "tests": lambda: [
            _t("sample", "예 1", "KR12345670"), _t("sample", "예 2", "KR12345671"),
            _t("edge", "빈 문자열", ""), _t("edge", "소문자", "kr12345670"), _t("edge", "9글자", "KR1234567"),
            _t("edge", "11글자", "KR123456700"), _t("edge", "맞는 다른 번호", "AZ90817266"),
            _t("edge", "전각 숫자", "KR１２３４５６７0"), _t("edge", "윗첨자 숫자", "KR1234567²"),
            _t("edge", "독일어 대문자", "ÄB12345670"), _t("edge", "가운데 공백", "KR1234 670"),
            _t("big", "100만 글자", "KR" + "1" * 999_998),
        ],
        "slow": _slow_ticket,
        "rand": lambda r: ["".join(r.choice("AZ09k5 ") for _ in range(r.choice([9, 10, 10, 10, 11])))],
    },
    {
        "id": "m1_tie", "name": "점수가 같은 가장 긴 구간", "level": "보통", "func": "longest_tie",
        "signature": "def longest_tie(s: str) -> int:",
        "statement": (
            "두 팀 R과 B의 득점 기록 s가 있습니다. 글자 하나가 그 팀의 1점입니다. 이어진 구간(부분 문자열) 중 "
            "R 점수와 B 점수가 같은 가장 긴 구간의 길이를 돌려주세요. 그런 구간이 없으면 0입니다.\n\n"
            "제한: 0 <= len(s) <= 200,000, s는 'R'과 'B'로만 되어 있습니다.\n\n"
            "예 1: s = \"RRBRB\" -> 4\n"
            "예 2: s = \"RRR\" -> 0"
        ),
        "tests": lambda: [
            _t("sample", "예 1", "RRBRB"), _t("sample", "예 2", "RRR"),
            _t("edge", "빈 문자열", ""), _t("edge", "한 글자", "B"), _t("edge", "처음부터 끝까지", "RRBB"),
            _t("edge", "맨 앞부터 같은 구간", "RBRRRR"), _t("edge", "B로 시작", "BBRBRRRB"),
            _t("edge", "중간만", "RRRBRBBRRR"),
            _t("big", "20만 무작위", "".join(_rng(41).choice("RB") for _ in range(200_000))),
            _t("big", "R 10만 뒤 B 10만", "R" * 100_000 + "B" * 100_000),
            _t("big", "R만 20만", "R" * 200_000),
        ],
        "slow": _slow_tie,
        "rand": lambda r: ["".join(r.choice("RB") for _ in range(r.randint(0, 12)))],
    },
    {
        "id": "m2_pairs", "name": "예산 안에서 두 개 사기", "level": "보통", "func": "count_affordable_pairs",
        "signature": "def count_affordable_pairs(prices: list[int], budget: int) -> int:",
        "statement": (
            "prices[i]는 i번 물건의 가격입니다. 서로 다른 물건 두 개(i < j)를 골라 가격 합이 budget 이하가 되는 "
            "쌍이 몇 개인지 돌려주세요.\n\n"
            "제한: 0 <= len(prices) <= 200,000, 1 <= prices[i] <= 1,000,000,000, 1 <= budget <= 2,000,000,000\n\n"
            "예 1: prices = [3, 1, 4, 2], budget = 5 -> 4\n"
            "예 2: prices = [10, 20], budget = 5 -> 0"
        ),
        "tests": lambda: [
            _t("sample", "예 1", [3, 1, 4, 2], 5), _t("sample", "예 2", [10, 20], 5),
            _t("edge", "빈 배열", [], 10), _t("edge", "물건 하나", [1], 2), _t("edge", "같은 가격 넷", [2, 2, 2, 2], 4),
            _t("edge", "합이 딱 예산", [5, 5], 10), _t("edge", "아주 큰 가격", [10**9, 10**9, 1], 2 * 10**9),
            _t("edge", "아무것도 못 삼", [7, 8, 9], 14),
            _t("big", "20만 무작위", [_rng(51).randint(1, 10**9) for _ in range(200_000)], 10**9),
            _t("big", "20만 개 모두 1원", [1] * 200_000, 2),
        ],
        "slow": _slow_pairs,
        "rand": lambda r: [[r.randint(1, 9) for _ in range(r.randint(0, 8))], r.randint(1, 18)],
    },
    {
        "id": "m3_maze", "name": "가장 가까운 출구", "level": "보통", "func": "nearest_exit",
        "signature": "def nearest_exit(grid: list[str]) -> int:",
        "statement": (
            "미로 grid가 문자열 목록으로 주어집니다. 'S'는 시작 칸(정확히 1개), 'E'는 출구(0개 이상), "
            "'#'은 벽, '.'은 길입니다. 상하좌우로 한 칸 움직이면 1걸음입니다. S에서 가장 가까운 출구까지 "
            "걸음 수를 돌려주세요. 어느 출구에도 갈 수 없으면 -1입니다.\n\n"
            "제한: 1 <= 줄 수, 줄 길이 <= 500, 모든 줄의 길이는 같습니다.\n\n"
            "예 1: grid = [\"S.#\", \"..E\", \"#..\"] -> 3\n"
            "예 2: grid = [\"S#E\"] -> -1"
        ),
        "tests": lambda: [
            _t("sample", "예 1", ["S.#", "..E", "#.."]), _t("sample", "예 2", ["S#E"]),
            _t("edge", "출구 없음", ["S..", "..."]), _t("edge", "바로 옆 출구", ["SE"]), _t("edge", "S만 있는 1칸", ["S"]),
            _t("edge", "둘러싸인 시작", [".#.", "#S#", ".#E"]),
            _t("edge", "가까운 출구가 먼저 안 보임", ["E....", "####.", "S....", ".###.", "....E"]),
            _t("edge", "돌아가야 하는 길", ["S#...", ".#.#.", ".#.#.", "...#E"]),
            _t("big", "500x500 무작위 벽", _open_maze(61, 500, 0.3)),
            _t("big", "500x500 구불구불 외길", _snake_maze(500)),
        ],
        "slow": _slow_exit,
        "rand": lambda r: [_small_maze(r)],
    },
    {
        "id": "m4_stairs", "name": "부서진 계단 오르기", "level": "보통", "func": "count_stair_ways",
        "signature": "def count_stair_ways(n: int, broken: list[int]) -> int:",
        "statement": (
            "0번 칸에서 n번 칸까지 계단을 오릅니다. 한 번에 1칸, 2칸, 3칸 중 하나만큼 오를 수 있습니다. "
            "broken에 있는 칸은 부서져서 밟을 수 없습니다. n번 칸에 도착하는 방법의 수를 "
            "1,000,000,007로 나눈 나머지를 돌려주세요.\n\n"
            "제한: 0 <= n <= 500,000, 0 <= len(broken) <= 500,000, broken의 값은 1 이상 n 이하이고 "
            "같은 값이 여러 번 나올 수 있습니다.\n\n"
            "예 1: n = 4, broken = [] -> 7\n"
            "예 2: n = 4, broken = [2] -> 3"
        ),
        "tests": lambda: [
            _t("sample", "예 1", 4, []), _t("sample", "예 2", 4, [2]),
            _t("edge", "n = 0", 0, []), _t("edge", "n = 1", 1, []), _t("edge", "도착 칸이 부서짐", 3, [3]),
            _t("edge", "세 칸 연속 부서짐", 6, [1, 2, 3]), _t("edge", "같은 값 중복", 5, [2, 2, 2]),
            _t("edge", "나머지가 필요한 크기", 60, [7, 30]),
            _t("big", "n = 50만", 500_000, []),
            _t("big", "n = 50만, 부서진 칸 10만", 500_000, [_rng(71).randint(1, 499_999) for _ in range(100_000)]),
        ],
        "slow": _slow_stairs,
        "rand": lambda r: (lambda n: [n, [r.randint(1, n) for _ in range(r.randint(0, 3))] if n else []])(r.randint(0, 14)),
    },
    {
        "id": "h1_coupon", "name": "반값 쿠폰 한 장 최단 경로", "level": "어려움", "func": "cheapest_route",
        "signature": "def cheapest_route(n: int, roads: list[list[int]], start: int, end: int) -> int:",
        "statement": (
            "도시 0번부터 n-1번까지 있고, roads[i] = [a, b, cost]는 a와 b를 잇는 양방향 도로의 통행료입니다. "
            "반값 쿠폰이 한 장 있어서, 지나는 도로 중 하나의 통행료를 cost // 2(소수점 아래 버림)로 낼 수 있습니다. "
            "쿠폰은 쓰지 않아도 됩니다. start에서 end까지 가는 최소 비용을 돌려주세요. 갈 수 없으면 -1입니다.\n\n"
            "제한: 1 <= n <= 50,000, 0 <= len(roads) <= 100,000, 1 <= cost <= 1,000,000. "
            "같은 두 도시 사이에 도로가 여러 개 있을 수 있고, a == b인 도로도 있을 수 있습니다.\n\n"
            "예 1: n = 3, roads = [[0, 1, 10], [1, 2, 10], [0, 2, 25]], start = 0, end = 2 -> 12\n"
            "예 2: n = 2, roads = [], start = 0, end = 1 -> -1"
        ),
        "tests": lambda: [
            _t("sample", "예 1", 3, [[0, 1, 10], [1, 2, 10], [0, 2, 25]], 0, 2), _t("sample", "예 2", 2, [], 0, 1),
            _t("edge", "출발이 곧 도착", 3, [[0, 1, 5]], 1, 1),
            _t("edge", "최단 경로에 쿠폰 쓰면 손해", 3, [[0, 1, 1000], [0, 2, 400], [2, 1, 400]], 0, 1),
            _t("edge", "홀수 통행료", 2, [[0, 1, 7]], 0, 1),
            _t("edge", "같은 도시 사이 여러 도로", 2, [[0, 1, 9], [1, 0, 4], [0, 1, 20]], 1, 0),
            _t("edge", "자기 자신 도로와 끊긴 도시", 4, [[0, 0, 3], [0, 1, 2], [2, 3, 1]], 0, 3),
            _t("edge", "쿠폰은 한 장뿐", 4, [[0, 1, 10], [1, 2, 10], [2, 3, 10]], 0, 3),
            _t("big", "도시 5만, 도로 10만", 50_000, _big_roads(81, 50_000, 100_000), 0, 49_999),
            _t("big", "도시 5만 한 줄", 50_000, [[i, i + 1, 1 + i % 97] for i in range(49_999)], 0, 49_999),
        ],
        "slow": _slow_route,
        "rand": lambda r: (lambda n: [n, [[r.randrange(n), r.randrange(n), r.randint(1, 15)]
                                          for _ in range(r.randint(0, 7))], r.randrange(n), r.randrange(n)])(r.randint(1, 5)),
    },
    {
        "id": "h2_rooms", "name": "회의실 번호 배정", "level": "어려움", "func": "assign_rooms",
        "signature": "def assign_rooms(meetings: list[list[int]]) -> list[int]:",
        "statement": (
            "meetings[i] = [s, e]는 i번 회의가 s분에 시작해 e분에 끝난다는 뜻입니다 (s < e). 회의실은 1번, 2번, "
            "3번 ... 얼마든지 있습니다. 시작 시각이 이른 회의부터 (시작 시각이 같으면 입력 순서가 앞선 회의부터) "
            "그 시각에 비어 있는 회의실 중 번호가 가장 작은 곳에 넣습니다. 앞 회의가 e분에 끝난 방은 e분에 시작하는 "
            "회의가 바로 쓸 수 있습니다. 각 회의에 배정된 회의실 번호를 입력 순서대로 담아 돌려주세요.\n\n"
            "제한: 0 <= len(meetings) <= 200,000, 0 <= s < e <= 1,000,000,000\n\n"
            "예 1: meetings = [[0, 10], [5, 15], [10, 20]] -> [1, 2, 1]\n"
            "예 2: meetings = [[0, 10], [0, 4], [0, 2], [5, 6]] -> [1, 2, 3, 2]"
        ),
        "tests": lambda: [
            _t("sample", "예 1", [[0, 10], [5, 15], [10, 20]]), _t("sample", "예 2", [[0, 10], [0, 4], [0, 2], [5, 6]]),
            _t("edge", "빈 목록", []), _t("edge", "끝나는 순간 시작", [[1, 3], [3, 5], [5, 7]]),
            _t("edge", "입력이 시간순이 아님", [[10, 20], [0, 5], [5, 10], [0, 30]]),
            _t("edge", "번호 작은 방이 늦게 빔", [[0, 9], [0, 3], [0, 1], [4, 5], [2, 8]]),
            _t("edge", "시작 같으면 입력 순서", [[5, 6], [5, 9], [0, 5]]),
            _t("edge", "다 끝난 뒤 다시 1번", [[0, 2], [0, 2], [0, 2], [100, 101]]),
            _t("big", "20만 회의 무작위", _big_meetings(91, 200_000, 10**9)),
            _t("big", "20만 회의 모두 겹침", [[i, 10**9] for i in range(200_000)]),
        ],
        "slow": _slow_rooms,
        "rand": lambda r: [[(lambda s: [s, s + r.randint(1, 5)])(r.randint(0, 8)) for _ in range(r.randint(0, 7))]],
    },
    {
        "id": "h3_stack", "name": "상자 쌓기 (같은 크기 허용)", "level": "어려움", "func": "max_stack",
        "signature": "def max_stack(boxes: list[list[int]]) -> int:",
        "statement": (
            "boxes[i] = [w, h]는 상자의 가로와 세로입니다. 상자는 돌릴 수 없습니다. 상자 A 위에 상자 B를 올리려면 "
            "B의 가로 <= A의 가로, B의 세로 <= A의 세로여야 합니다 (같아도 됩니다). 상자를 골라 한 줄로 쌓을 때 "
            "최대 몇 개까지 쌓을 수 있는지 돌려주세요.\n\n"
            "제한: 0 <= len(boxes) <= 200,000, 1 <= w, h <= 1,000,000,000\n\n"
            "예 1: boxes = [[3, 3], [1, 2], [2, 1], [2, 2]] -> 3\n"
            "예 2: boxes = [[5, 5], [5, 5]] -> 2"
        ),
        "tests": lambda: [
            _t("sample", "예 1", [[3, 3], [1, 2], [2, 1], [2, 2]]), _t("sample", "예 2", [[5, 5], [5, 5]]),
            _t("edge", "빈 목록", []), _t("edge", "하나", [[4, 7]]),
            _t("edge", "가로가 모두 같음", [[1, 1], [1, 2], [1, 3]]),
            _t("edge", "세로가 모두 같음", [[3, 1], [1, 1], [2, 1]]),
            _t("edge", "엇갈림", [[1, 5], [2, 4], [3, 3], [4, 2], [5, 1]]),
            _t("edge", "같은 가로 섞임", [[2, 3], [2, 1], [1, 2], [3, 3], [2, 2], [1, 4]]),
            _t("big", "20만 무작위", _big_boxes(101, 200_000)),
            _t("big", "20만 개 같은 상자", [[7, 7]] * 200_000),
        ],
        "slow": _slow_stack,
        "rand": lambda r: [[[r.randint(1, 4), r.randint(1, 4)] for _ in range(r.randint(0, 8))]],
    },
]
REF = {"compress_runs": compress_runs, "biggest_rise_day": biggest_rise_day, "valid_ticket": valid_ticket,
       "longest_tie": longest_tie, "count_affordable_pairs": count_affordable_pairs, "nearest_exit": nearest_exit,
       "count_stair_ways": count_stair_ways, "cheapest_route": cheapest_route, "assign_rooms": assign_rooms,
       "max_stack": max_stack}


def _small_maze(r):
    rows, cols = r.randint(1, 4), r.randint(1, 4)
    cells = [r.choice("..#E") for _ in range(rows * cols)]
    cells[r.randrange(rows * cols)] = "S"
    return ["".join(cells[i * cols:(i + 1) * cols]) for i in range(rows)]


@cache
def tests_of(task_id):
    """숨은 테스트에 정답을 붙여 돌려준다 (한 번만 만든다)."""
    t = next(t for t in TASKS if t["id"] == task_id)
    out = t["tests"]()
    for case in out:
        case["expected"] = REF[t["func"]](*case["args"])
    return out


def check(rounds=300):
    """정답 풀이와 느린 풀이를 작은 무작위 입력에서 비교하고, 숨은 테스트 정답도 느린 풀이로 맞춰 본다."""
    r = _rng(7)
    for t in TASKS:
        ref = REF[t["func"]]
        for _ in range(rounds):
            args = t["rand"](r)
            a, b = ref(*args), t["slow"](*args)
            assert a == b, (t["id"], args, a, b)
        small = [c for c in tests_of(t["id"]) if c["kind"] != "big"]
        for c in small:
            assert c["expected"] == t["slow"](*c["args"]), (t["id"], c["note"])
        kinds = [c["kind"] for c in tests_of(t["id"])]
        print(f"{t['id']}: 무작위 {rounds}번 일치, 테스트 {len(kinds)}개 "
              f"(예 {kinds.count('sample')} · 경계 {kinds.count('edge')} · 큰 입력 {kinds.count('big')})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    if ap.parse_args().check:
        check()
