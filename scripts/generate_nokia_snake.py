#!/usr/bin/env python3
"""
Nokia Snake II Pixel Contribution Grid Animator for @hZsFN (hZs-1).

Features:
  - Fetches the real 53x7 GitHub contribution calendar via GraphQL (or HTML fallback).
  - Runs a collision-free BFS snake AI that eats all contribution cells and
    genuinely GROWS LONGER as it eats (from length 3 up to 40+ segments).
  - Pixel-accurate Nokia Snake II sprites:
      * 7x7 head with eyes, tapered snout & flickering tongue
      * 7x7 segmented body with pinched waist & classic chevron (^) scale pattern
      * 7x7 seamless L-turn corner segment
      * 7x7 tapered tail
      * 5x5 retro dot-matrix contribution cells on subtle pixel grid
  - Dual-theme output (Dark: Night Ops HUD / Light: Daylight Archive HUD):
      * assets/nokia-snake-dark.svg
      * assets/nokia-snake-light.svg
  - Pure SVG + CSS steps(1) animation (zero JavaScript, 100% GitHub README compatible).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import urllib.request
from collections import deque
from pathlib import Path
from typing import Any

USERNAME = "hZsFN"
ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

FONT_MONO = (
    "'Cascadia Code', 'JetBrains Mono', 'SFMono-Regular', "
    "Consolas, 'Liberation Mono', monospace"
)

LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

# Direction vectors: (dx, dy) -> rotation degrees relative to "facing right (1,0)"
DIR_TO_DEG = {
    (1, 0): 0,
    (0, 1): 90,
    (-1, 0): 180,
    (0, -1): 270,
}

# Turn corner rotation: base #nokia-turn connects LEFT (-1,0) and DOWN (0,1).
# Key is frozenset of the two neighbor offset vectors from current cell.
TURN_TO_DEG = {
    frozenset({(-1, 0), (0, 1)}): 0,
    frozenset({(0, -1), (-1, 0)}): 90,
    frozenset({(1, 0), (0, -1)}): 180,
    frozenset({(0, 1), (1, 0)}): 270,
}

THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "bg": "#070B14",
        "screen_bg": "#040812",
        "border": "#1E2D4A",
        "border_hi": "#334E7A",
        "screen_border": "#1D3557",
        "bar_bg": "#1D4ED8",
        "bar_fg": "#F8FAFC",
        "yellow": "#FACC15",
        "grid_line": "#0F223D",
        "text": "#F1F5F9",
        "text_sub": "#94A3B8",
        "text_muted": "#607594",
        "cyan": "#38BDF8",
        "amber": "#F5C451",
        "magenta": "#A855F7",
        # Classic Nokia CRT bright lime-green snake + dark scale pattern + glowing cobalt/cyan dot cells
        "snake_body": "#5CE65C",
        "snake_hi": "#D9F99D",
        "snake_pattern": "#14451E",
        "snake_eye": "#020617",
        "snake_tongue": "#FACC15",
        "cell_empty": "#0A1726",
        "cell_levels": [
            "#0A1726",  # 0 (empty)
            "#1E3A8A",  # 1
            "#1D4ED8",  # 2
            "#38BDF8",  # 3
            "#A855F7",  # 4 (singularity violet peak!)
        ],
    },
    "light": {
        "bg": "#F5F7FA",
        "screen_bg": "#EEF3FA",
        "border": "#CBD5E1",
        "border_hi": "#0F172A",
        "screen_border": "#94A3B8",
        "bar_bg": "#0B0F19",
        "bar_fg": "#FFFFFF",
        "yellow": "#FACC15",
        "grid_line": "#D8E2F0",
        "text": "#0B0F19",
        "text_sub": "#475569",
        "text_muted": "#7C8EA6",
        "cyan": "#0284C7",
        "amber": "#D97706",
        "magenta": "#7C3AED",
        # Classic Nokia LCD crisp emerald-forest green snake on blueprint grid
        "snake_body": "#15803D",
        "snake_hi": "#4ADE80",
        "snake_pattern": "#052E16",
        "snake_eye": "#020617",
        "snake_tongue": "#DB2777",
        "cell_empty": "#E2E8F0",
        "cell_levels": [
            "#E2E8F0",  # 0 (empty)
            "#93C5FD",  # 1
            "#3B82F6",  # 2
            "#1D4ED8",  # 3
            "#7C3AED",  # 4
        ],
    },
}


def fetch_contributions() -> tuple[int, list[list[int]]]:
    """Return (total_contributions, grid[y][x]) where x in 0..W-1, y in 0..6."""
    query = (
        "query($login:String!){user(login:$login){contributionsCollection{"
        "contributionCalendar{totalContributions weeks{contributionDays{"
        "contributionCount contributionLevel weekday}}}}}}"
    )
    data = None
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

    if token:
        try:
            payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8")
            req = urllib.request.Request(
                "https://api.github.com/graphql",
                data=payload,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "User-Agent": "hZsFN-nokia-snake",
                },
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception:
            data = None

    if data is None:
        try:
            raw = subprocess.check_output(
                ["gh", "api", "graphql", "-f", f"query={query}", "-f", f"login={USERNAME}"],
                text=True,
                encoding="utf-8",
            )
            data = json.loads(raw)
        except Exception:
            data = None

    if data and "data" in data and data["data"].get("user"):
        cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        weeks = cal["weeks"]
        w = len(weeks)
        grid = [[0] * w for _ in range(7)]
        for x, week in enumerate(weeks):
            for day in week["contributionDays"]:
                y = int(day["weekday"])
                lv = LEVEL_MAP.get(day["contributionLevel"], 0)
                if lv == 0 and int(day.get("contributionCount", 0)) > 0:
                    lv = 1
                grid[y][x] = lv
        return int(cal["totalContributions"]), grid

    # Fallback: parse public HTML contribution graph
    try:
        req = urllib.request.Request(
            f"https://github.com/users/{USERNAME}/contributions",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        html_text = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", errors="ignore")
        cells = re.findall(
            r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', html_text
        )
        if cells:
            cells.sort(key=lambda kv: kv[0])
            w = (len(cells) + 6) // 7
            grid = [[0] * w for _ in range(7)]
            for idx, (_, lv_s) in enumerate(cells):
                x, y = divmod(idx, 7)
                if x < w:
                    grid[y][x] = int(lv_s)
            total = sum(1 for _, lv_s in cells if int(lv_s) > 0)
            return total, grid
    except Exception:
        pass

    # Deterministic fallback pattern if completely offline
    w = 53
    grid = [[0] * w for _ in range(7)]
    for x in range(8, 50, 3):
        grid[(x * 2) % 7][x] = (x % 4) + 1
    return 100, grid


def bfs_shortest(
    start: tuple[int, int],
    goals: set[tuple[int, int]],
    blocked: set[tuple[int, int]],
    w: int,
    h: int,
) -> list[tuple[int, int]] | None:
    """BFS returning path [next_step, ..., goal] or None."""
    q: deque[tuple[int, int]] = deque([start])
    parent: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    while q:
        cur = q.popleft()
        if cur in goals and cur != start:
            path = []
            node: tuple[int, int] | None = cur
            while node is not None and node != start:
                path.append(node)
                node = parent[node]
            path.reverse()
            return path
        cx, cy = cur
        # Prefer horizontal continuity for clean Nokia sweeps
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = cx + dx, cy + dy
            nxt = (nx, ny)
            if 0 <= nx < w and 0 <= ny < h and nxt not in parent and nxt not in blocked:
                parent[nxt] = cur
                q.append(nxt)
    return None


def can_reach(
    start: tuple[int, int],
    target: tuple[int, int],
    blocked: set[tuple[int, int]],
    w: int,
    h: int,
) -> bool:
    if start == target:
        return True
    q: deque[tuple[int, int]] = deque([start])
    seen = {start}
    while q:
        cx, cy = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = cx + dx, cy + dy
            nxt = (nx, ny)
            if nxt == target:
                return True
            if 0 <= nx < w and 0 <= ny < h and nxt not in seen and nxt not in blocked:
                seen.add(nxt)
                q.append(nxt)
    return False


def simulate_nokia_snake(
    grid: list[list[int]], max_length: int = 38
) -> tuple[list[list[tuple[int, int]]], dict[tuple[int, int], int]]:
    """
    Simulate a Nokia snake starting at length 3 that eats contribution cells
    and genuinely grows longer with each meal!

    Returns:
      frames: list of snake body coordinate lists [head, seg1, ..., tail]
      eaten_at: {(x, y): frame_index}
    """
    h = len(grid)
    w = len(grid[0])

    foods: set[tuple[int, int]] = {
        (x, y) for y in range(h) for x in range(w) if grid[y][x] > 0
    }

    # Start just a few columns left of the earliest contribution so eating begins immediately!
    min_food_x = min((x for x, _ in foods), default=4)
    start_head_x = max(2, min_food_x - 4)
    start_y = 3
    for y_try in (3, 2, 4, 1, 5, 0, 6):
        if all((start_head_x - dx, y_try) not in foods for dx in (0, 1, 2)):
            start_y = y_try
            break

    snake: list[tuple[int, int]] = [
        (start_head_x, start_y),
        (start_head_x - 1, start_y),
        (start_head_x - 2, start_y),
    ]
    frames: list[list[tuple[int, int]]] = [list(snake)]
    eaten_at: dict[tuple[int, int], int] = {}

    # Eat if starting cells happened to contain food
    for pt in snake:
        if pt in foods:
            foods.remove(pt)
            eaten_at[pt] = 0

    foods_eaten = 0
    max_steps = 420
    step = 0

    while foods and step < max_steps:
        head = snake[0]
        tail = snake[-1]
        # Tail moves away unless we grow on this exact step
        body_except_tail = set(snake[:-1])

        # Try finding shortest path to nearest food whose first step keeps tail reachable
        path = bfs_shortest(head, foods, body_except_tail, w, h)
        chosen_next: tuple[int, int] | None = None

        if path:
            nxt = path[0]
            will_eat = nxt in foods
            will_grow = will_eat and len(snake) < max_length and (
                foods_eaten < 16 or foods_eaten % 2 == 0
            )
            sim_snake = [nxt] + (snake if will_grow else snake[:-1])
            sim_blocked = set(sim_snake[:-1])
            if can_reach(sim_snake[0], sim_snake[-1], sim_blocked, w, h):
                chosen_next = nxt

        if chosen_next is None:
            # Safe fallback: pick neighbor that can reach tail and is closest to nearest food
            best_score = -10**9
            for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                nx, ny = head[0] + dx, head[1] + dy
                nxt = (nx, ny)
                if not (0 <= nx < w and 0 <= ny < h) or nxt in body_except_tail:
                    continue
                will_eat = nxt in foods
                will_grow = will_eat and len(snake) < max_length and (
                    foods_eaten < 16 or foods_eaten % 2 == 0
                )
                sim_snake = [nxt] + (snake if will_grow else snake[:-1])
                sim_blocked = set(sim_snake[:-1])
                safe = can_reach(sim_snake[0], sim_snake[-1], sim_blocked, w, h)
                # Manhattan distance to nearest food
                min_d = min(abs(nx - fx) + abs(ny - fy) for fx, fy in foods)
                score = (10000 if safe else 0) + (500 if will_eat else 0) - min_d * 5
                if score > best_score:
                    best_score = score
                    chosen_next = nxt

        if chosen_next is None:
            break

        step += 1
        ate = chosen_next in foods
        if ate:
            foods.remove(chosen_next)
            eaten_at[chosen_next] = step
            should_grow = len(snake) < max_length and (
                foods_eaten < 16 or foods_eaten % 2 == 0
            )
            foods_eaten += 1
            if should_grow:
                snake = [chosen_next] + snake
            else:
                snake = [chosen_next] + snake[:-1]
        else:
            snake = [chosen_next] + snake[:-1]

        frames.append(list(snake))

    # Victory cruise (12 extra steps showing off the fully grown Nokia snake)
    for _ in range(14):
        head = snake[0]
        body_except_tail = set(snake[:-1])
        prev_dir = (head[0] - snake[1][0], head[1] - snake[1][1])
        # Prefer continuing straight, then turning safely
        dirs = [prev_dir] + [
            d for d in ((1, 0), (0, 1), (-1, 0), (0, -1)) if d != prev_dir
        ]
        moved = False
        for dx, dy in dirs:
            nx, ny = head[0] + dx, head[1] + dy
            nxt = (nx, ny)
            if not (0 <= nx < w and 0 <= ny < h) or nxt in body_except_tail:
                continue
            sim_snake = [nxt] + snake[:-1]
            if can_reach(sim_snake[0], sim_snake[-1], set(sim_snake[:-1]), w, h):
                snake = sim_snake
                frames.append(list(snake))
                moved = True
                break
        if not moved:
            break

    return frames, eaten_at


def pixel_rects(
    pattern: list[str],
    palette: dict[str, str],
    px_size: float = 2.0,
    gap: float = 0.24,
) -> str:
    """
    Convert a 7x7 ASCII sprite centered at (0, 0) into crisp dot-matrix SVG rects.
    Each cell is 14x14 units (7 pixels * 2 units), centered at (0, 0) => [-7, +7].
    """
    rows = len(pattern)
    cols = len(pattern[0])
    off_x = -(cols * px_size) / 2.0
    off_y = -(rows * px_size) / 2.0
    w = px_size - gap
    out = []
    for r, row in enumerate(pattern):
        for c, ch in enumerate(row):
            col = palette.get(ch)
            if not col:
                continue
            x = off_x + c * px_size + gap / 2.0
            y = off_y + r * px_size + gap / 2.0
            out.append(
                f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{w:.2f}" '
                f'rx="0.22" fill="{col}"/>'
            )
    return "\n      ".join(out)


def build_sprites(theme: dict[str, Any]) -> str:
    """
    Build pixel-faithful Nokia Snake II sprites (facing RIGHT = 0 deg):
      - #nokia-head: 7x7 classic wide head with 2 eyes, tapered nose, protruding tongue
      - #nokia-body: 7x7 pinched-waist segment with classic chevron (^) dark scale mark
      - #nokia-turn: 7x7 seamless L-corner connecting LEFT (-1,0) and DOWN (0,1)
      - #nokia-tail: 7x7 rounded tapered tail with chevron mark
    """
    pal = {
        "#": theme["snake_body"],
        "H": theme["snake_hi"],
        "v": theme["snake_pattern"],
        "e": theme["snake_eye"],
        "t": theme["snake_tongue"],
    }

    # Facing RIGHT -> (rotate 90 deg clockwise to match user's downward photo!)
    head_art = [
        ".##H...",
        ".###H..",
        "###e##.",
        "#####Ht",
        "###e##.",
        ".###H..",
        ".##H...",
    ]

    # Segmented Nokia body facing RIGHT ->
    # When rotated 90 deg CW (facing DOWN), the dark chevron 'v' points UP (^) just like the photo!
    body_art = [
        ".......",
        ".#HH#..",
        "###v###",
        "##v#H##",
        "###v###",
        ".#HH#..",
        ".......",
    ]

    # Seamless L-turn connecting LEFT (-1,0) and DOWN (0,1)
    turn_art = [
        ".......",
        ".#HH#..",
        "###v##.",
        "##v#H#.",
        "###v##.",
        ".#H#H#.",
        "..###..",
    ]

    # Tapered tail facing RIGHT -> (tip on left, connects to body on right)
    tail_art = [
        ".......",
        "..#H#..",
        ".##v###",
        ".#v#H##",
        ".##v###",
        "..#H#..",
        ".......",
    ]

    return f"""
    <g id="nokia-head">
      {pixel_rects(head_art, pal)}
    </g>
    <g id="nokia-body">
      {pixel_rects(body_art, pal)}
    </g>
    <g id="nokia-turn">
      {pixel_rects(turn_art, pal)}
    </g>
    <g id="nokia-tail">
      {pixel_rects(tail_art, pal)}
    </g>"""


def build_dot_cell_defs(theme: dict[str, Any]) -> str:
    """5x5 dot-matrix contribution cell templates (centered in 14x14 cell), levels 1..4."""
    defs = []
    # 5x5 grid inside 14x14 cell -> 5 pixels * 2.0 = 10px, inset 2px on each side
    for lv in range(1, 5):
        col = theme["cell_levels"][lv]
        rects = []
        for r in range(5):
            for c in range(5):
                x = 2.0 + c * 2.0 + 0.22
                y = 2.0 + r * 2.0 + 0.22
                rects.append(
                    f'<rect x="{x:.2f}" y="{y:.2f}" width="1.56" height="1.56" rx="0.2" fill="{col}"/>'
                )
        defs.append(f'    <g id="cell-lv{lv}">\n      ' + "".join(rects) + "\n    </g>")
    return "\n".join(defs)


def render_nokia_svg(
    theme_name: str,
    total_contribs: int,
    grid: list[list[int]],
    frames: list[list[tuple[int, int]]],
    eaten_at: dict[tuple[int, int], int],
) -> str:
    c = THEMES[theme_name]
    h_cells = len(grid)
    w_cells = len(grid[0])

    svg_w, svg_h = 960, 212
    cell = 14  # logical pixel cell (7x7 * 2)
    board_w = w_cells * cell  # 53 * 14 = 742
    board_h = h_cells * cell  # 7 * 14 = 98

    # Scale board cleanly to 868px wide inside 960px HUD frame (46px margins!)
    scale = 868.0 / board_w
    board_ox = 46.0
    board_oy = 62.0

    n_frames = len(frames)
    frame_sec = 0.095  # crisp classic Nokia tick speed (~10.5 steps/sec)
    duration = round(n_frames * frame_sec, 2)

    start_len = len(frames[0])
    max_len = max(len(f) for f in frames)
    foods_total = len(eaten_at)

    # Precompute each frame's sprite type, (cx, cy), and rotation for every segment slot!
    # Slot 0 = head (always #nokia-head)
    # Slot max_len-1 = tail? NO: because the snake GROWS, the tail moves from index 2 -> 3 -> ... -> max_len-1!
    # Solution: render ONE dedicated tail sprite (#nokia-tail) that tracks frames[f][-1],
    # ONE dedicated head sprite (#nokia-head) that tracks frames[f][0],
    # and for middle body slots k = 1 .. max_len-2:
    #   - render a straight body <use href="#nokia-body"> AND a turn <use href="#nokia-turn">?
    #   Even cleaner & 50% smaller: track (x, y, deg, is_turn) per middle slot k:
    #   actually each middle slot k has a pair (.b-k straight, .t-k turn) — wait, only frames where it turns
    #   need .t-k visible! That keeps keyframes super compact AND gives 100% seamless Nokia corners!

    def pct(frame_idx: int) -> str:
        return f"{(frame_idx / n_frames) * 100:.3f}%"

    css_rules: list[str] = []

    # 1. Head keyframes (slot 0)
    head_kf: list[str] = []
    last_head_state = None
    for f_idx, snake in enumerate(frames):
        hx, hy = snake[0]
        nx, ny = snake[1]
        dx, dy = hx - nx, hy - ny
        deg = DIR_TO_DEG.get((dx, dy), 0)
        cx = hx * cell + cell // 2
        cy = hy * cell + cell // 2
        state = (cx, cy, deg)
        if state != last_head_state:
            head_kf.append(
                f"{pct(f_idx)}{{transform:translate({cx}px,{cy}px) rotate({deg}deg)}}"
            )
            last_head_state = state
    head_kf.append(f"100%{{transform:translate({last_head_state[0]}px,{last_head_state[1]}px) rotate({last_head_state[2]}deg)}}")
    css_rules.append(f"@keyframes sh{{{''.join(head_kf)}}}")
    css_rules.append(f".sh{{animation:sh {duration}s steps(1,end) infinite}}")

    # 2. Tail keyframes (tracks snake[-1] across ALL growth stages!)
    tail_kf: list[str] = []
    last_tail_state = None
    for f_idx, snake in enumerate(frames):
        tx, ty = snake[-1]
        px, py = snake[-2]
        dx, dy = px - tx, py - ty
        deg = DIR_TO_DEG.get((dx, dy), 0)
        cx = tx * cell + cell // 2
        cy = ty * cell + cell // 2
        state = (cx, cy, deg)
        if state != last_tail_state:
            tail_kf.append(
                f"{pct(f_idx)}{{transform:translate({cx}px,{cy}px) rotate({deg}deg)}}"
            )
            last_tail_state = state
    tail_kf.append(f"100%{{transform:translate({last_tail_state[0]}px,{last_tail_state[1]}px) rotate({last_tail_state[2]}deg)}}")
    css_rules.append(f"@keyframes st{{{''.join(tail_kf)}}}")
    css_rules.append(f".st{{animation:st {duration}s steps(1,end) infinite}}")

    # 3. Middle body slots k = 1 .. max_len - 2
    # Each slot k is visible only on frames where k < len(snake) - 1.
    mid_elements: list[str] = []
    for k in range(1, max_len - 1):
        straight_kf: list[str] = []
        turn_kf: list[str] = []
        last_s: Any = None
        last_t: Any = None
        has_turn = False

        for f_idx, snake in enumerate(frames):
            if k >= len(snake) - 1:
                s_state = ("off",)
                t_state = ("off",)
            else:
                cx_cell, cy_cell = snake[k]
                prev_pt = snake[k - 1]  # toward head
                next_pt = snake[k + 1]  # toward tail
                v_head = (prev_pt[0] - cx_cell, prev_pt[1] - cy_cell)
                v_tail = (next_pt[0] - cx_cell, next_pt[1] - cy_cell)
                cx = cx_cell * cell + cell // 2
                cy = cy_cell * cell + cell // 2

                # Straight if opposite vectors
                if v_head[0] + v_tail[0] == 0 and v_head[1] + v_tail[1] == 0:
                    deg = DIR_TO_DEG.get(v_head, 0)
                    s_state = ("on", cx, cy, deg)
                    t_state = ("off",)
                else:
                    deg = TURN_TO_DEG.get(frozenset({v_head, v_tail}), 0)
                    s_state = ("off",)
                    t_state = ("on", cx, cy, deg)
                    has_turn = True

            if s_state != last_s:
                if s_state[0] == "off":
                    straight_kf.append(f"{pct(f_idx)}{{opacity:0}}")
                else:
                    _, x, y, d = s_state
                    straight_kf.append(
                        f"{pct(f_idx)}{{opacity:1;transform:translate({x}px,{y}px) rotate({d}deg)}}"
                    )
                last_s = s_state

            if t_state != last_t:
                if t_state[0] == "off":
                    turn_kf.append(f"{pct(f_idx)}{{opacity:0}}")
                else:
                    _, x, y, d = t_state
                    turn_kf.append(
                        f"{pct(f_idx)}{{opacity:1;transform:translate({x}px,{y}px) rotate({d}deg)}}"
                    )
                last_t = t_state

        if straight_kf:
            straight_kf.append(
                "100%{opacity:0}"
                if last_s[0] == "off"
                else f"100%{{opacity:1;transform:translate({last_s[1]}px,{last_s[2]}px) rotate({last_s[3]}deg)}}"
            )
            css_rules.append(f"@keyframes sb{k}{{{''.join(straight_kf)}}}")
            css_rules.append(f".sb{k}{{opacity:0;animation:sb{k} {duration}s steps(1,end) infinite}}")
            mid_elements.append(f'<g class="sb{k}"><use href="#nokia-body"/></g>')

        if has_turn and turn_kf:
            turn_kf.append(
                "100%{opacity:0}"
                if last_t[0] == "off"
                else f"100%{{opacity:1;transform:translate({last_t[1]}px,{last_t[2]}px) rotate({last_t[3]}deg)}}"
            )
            css_rules.append(f"@keyframes sc{k}{{{''.join(turn_kf)}}}")
            css_rules.append(f".sc{k}{{opacity:0;animation:sc{k} {duration}s steps(1,end) infinite}}")
            mid_elements.append(f'<g class="sc{k}"><use href="#nokia-turn"/></g>')

    # 4. Food cells disappear at the exact frame eaten, then reset at loop end
    food_elements: list[str] = []
    # Group cells eaten on the same frame (usually 1 per frame) for super tiny CSS
    for idx, ((fx, fy), eat_frame) in enumerate(sorted(eaten_at.items(), key=lambda kv: kv[1])):
        lv = grid[fy][fx]
        if lv <= 0:
            continue
        p_eat = pct(eat_frame)
        cls = f"f{idx}"
        css_rules.append(
            f"@keyframes {cls}{{0%{{opacity:1}}{p_eat}{{opacity:0}}100%{{opacity:0}}}}"
            f".{cls}{{animation:{cls} {duration}s steps(1,end) infinite}}"
        )
        food_elements.append(
            f'<use href="#cell-lv{lv}" x="{fx * cell}" y="{fy * cell}" class="{cls}"/>'
        )

    # Static cells (if any food remained uneaten)
    for y in range(h_cells):
        for x in range(w_cells):
            if grid[y][x] > 0 and (x, y) not in eaten_at:
                food_elements.append(
                    f'<use href="#cell-lv{grid[y][x]}" x="{x * cell}" y="{y * cell}"/>'
                )

    # Progress bar synced with food consumption
    css_rules.append(
        f"@keyframes prog{{0%{{transform:scaleX(0.05)}}92%{{transform:scaleX(1)}}100%{{transform:scaleX(1)}}}}"
        f".prog-bar{{transform-origin:46px 190px;animation:prog {duration}s linear infinite}}"
    )

    # Subtle subtle grid lines inside screen
    grid_paths = []
    for x in range(w_cells + 1):
        gx = x * cell
        grid_paths.append(f"M{gx},0 V{board_h}")
    for y in range(h_cells + 1):
        gy = y * cell
        grid_paths.append(f"M0,{gy} H{board_w}")
    grid_d = " ".join(grid_paths)

    # Sharp architectural corner brackets (Refs 1, 2, 6)
    cross = (
        f'<path d="M7,15 V7 H15 '
        f'M{svg_w - 15},7 H{svg_w - 7} V15 '
        f'M7,{svg_h - 15} V{svg_h - 7} H15 '
        f'M{svg_w - 15},{svg_h - 7} H{svg_w - 7} V{svg_h - 15}" '
        f'fill="none" stroke="{c["border_hi"]}" stroke-width="1.2"/>'
    )

    glow_def = (
        """
    <filter id="snakeGlow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="0.9" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>"""
        if theme_name == "dark"
        else """
    <filter id="snakeGlow"><feMerge><feMergeNode in="SourceGraphic"/></feMerge></filter>"""
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}" role="img" aria-label="Nokia Snake II Contribution Grid Animation for hZsFN">
  <defs>
    {glow_def}
    {build_dot_cell_defs(c)}
    {build_sprites(c)}
  </defs>
  <style>
    {"".join(css_rules)}
    @media (prefers-reduced-motion: reduce) {{
      .sh, .st, .prog-bar {{ animation-play-state: paused; }}
    }}
  </style>

  <!-- Outer Architectural Frame -->
  <rect x="0.5" y="0.5" width="{svg_w - 1}" height="{svg_h - 1}" rx="6" fill="{c['bg']}" stroke="{c['border']}" stroke-width="1"/>
  {cross}

  <!-- Top Foundation High-Contrast Label Bar + Yellow Marker -->
  <rect x="40" y="16" width="336" height="20" fill="{c['bar_bg']}"/>
  <text x="50" y="29.5" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="1.6" fill="{c['bar_fg']}">SEC-06 // NOKIA SNAKE II MATRIX</text>
  <rect x="367" y="20" width="4" height="12" fill="{c['yellow']}"/>
  <text x="920" y="29.5" text-anchor="end" font-family="{FONT_MONO}" font-size="10" letter-spacing="1.2" fill="{c['text_muted']}">CONTRIBS {total_contribs} · FOODS {foods_total} · LEN {start_len:02d} → {max_len:02d}</text>
  <line x1="40" y1="43" x2="920" y2="43" stroke="{c['border']}" stroke-width="0.9"/>

  <!-- Retro Dot-Matrix LCD Screen Bezel -->
  <rect x="40" y="54" width="880" height="126" rx="4" fill="{c['screen_bg']}" stroke="{c['screen_border']}" stroke-width="1.2"/>

  <!-- Scaled 53x7 Pixel Matrix -->
  <g transform="translate({board_ox:.1f}, {board_oy:.1f}) scale({scale:.5f})">
    <!-- Subtle pixel grid lines -->
    <path d="{grid_d}" fill="none" stroke="{c['grid_line']}" stroke-width="0.45"/>

    <!-- Contribution Dot-Matrix Food Cells -->
    <g>
      {"".join(food_elements)}
    </g>

    <!-- Growing Nokia Pixel Snake -->
    <g filter="url(#snakeGlow)">
      {"".join(mid_elements)}
      <g class="st"><use href="#nokia-tail"/></g>
      <g class="sh"><use href="#nokia-head"/></g>
    </g>
  </g>

  <!-- Bottom HUD Growth Progress & Status -->
  <rect x="46" y="189" width="590" height="3" rx="1.5" fill="{c['border']}"/>
  <rect x="46" y="189" width="590" height="3" rx="1.5" fill="{c['snake_body']}" class="prog-bar"/>
  <text x="914" y="194" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="1.2" fill="{c['text_muted']}">AUTO-GROW · {n_frames} STEPS · {duration}S LOOP</text>
</svg>
"""


def main() -> int:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    total_contribs, grid = fetch_contributions()
    frames, eaten_at = simulate_nokia_snake(grid, max_length=38)
    max_len = max(len(f) for f in frames)

    for theme_name in ("dark", "light"):
        svg = render_nokia_svg(theme_name, total_contribs, grid, frames, eaten_at)
        out_path = ASSETS_DIR / f"nokia-snake-{theme_name}.svg"
        out_path.write_text(svg, encoding="utf-8")
        print(
            f"Generated {out_path.name}: {len(svg.encode('utf-8')):,} bytes "
            f"(frames={len(frames)}, foods_eaten={len(eaten_at)}, max_len={max_len})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
