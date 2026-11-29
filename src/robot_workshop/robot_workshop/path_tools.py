"""Smoother routes on top of your 4-connected A* (astar.py is left untouched).

AI-ASSISTED (Claude). No ROS in this file, so it is testable anywhere.

Three additions:

* ``search8``      8-direction A* with the octile heuristic.  Diagonal steps are
                   only allowed when both neighbouring cells are free, so the
                   path never squeezes through a wall corner.
* clearance cost   optional soft penalty near obstacles, so routes keep to the
                   middle of doorways and corridors instead of grazing the
                   inflated edge.  Needs scipy; silently skipped without it.
* ``shorten_path`` line-of-sight shortcutting on the same blocked grid, then
                   resampling at a fixed spacing for the pure pursuit controller.
"""

from __future__ import annotations

import heapq
import math

import numpy as np

SQRT2 = math.sqrt(2.0)
_MOVES = ((-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
          (-1, -1, SQRT2), (-1, 1, SQRT2), (1, -1, SQRT2), (1, 1, SQRT2))


def clearance_penalty(blocked, resolution, margin_m=0.45, weight=2.0):
    """Extra cost per step for cells close to a blocked cell (0 when far).

    Returns None when scipy is not installed, which turns the penalty off.
    """
    try:
        from scipy import ndimage
    except ImportError:
        return None
    dist = ndimage.distance_transform_edt(~blocked) * resolution
    return weight * np.clip((margin_m - dist) / margin_m, 0.0, 1.0)


def search8(blocked, start, goal, penalty=None, heuristic=True):
    """8-direction A*.  Returns (path_as_row_col_pairs, expanded_cells).

    ``heuristic=False`` drops the estimate, which turns the search into 8-connected Dijkstra.
    """
    rows, cols = blocked.shape
    for cell in (start, goal):
        if not (0 <= cell[0] < rows and 0 <= cell[1] < cols) or blocked[cell]:
            raise ValueError("start and goal must be free cells")

    def h(cell):
        if not heuristic:
            return 0.0
        dr, dc = abs(cell[0] - goal[0]), abs(cell[1] - goal[1])
        return (dr + dc) + (SQRT2 - 2.0) * min(dr, dc)         # octile distance

    cost = {start: 0.0}
    parent = {start: start}
    closed = set()
    serial = 0
    frontier = [(h(start), serial, start)]
    while frontier:
        _, _, cell = heapq.heappop(frontier)
        if cell in closed:
            continue
        closed.add(cell)
        if cell == goal:
            path = [goal]
            while path[-1] != start:
                path.append(parent[path[-1]])
            return path[::-1], len(closed)
        for dr, dc, step in _MOVES:
            nb = (cell[0] + dr, cell[1] + dc)
            if not (0 <= nb[0] < rows and 0 <= nb[1] < cols) or blocked[nb] or nb in closed:
                continue
            if dr and dc and (blocked[cell[0] + dr, cell[1]] or blocked[cell[0], cell[1] + dc]):
                continue                                         # no corner cutting
            extra = step * penalty[nb] if penalty is not None else 0.0
            new_cost = cost[cell] + step + extra
            if new_cost < cost.get(nb, float("inf")):
                cost[nb] = new_cost
                parent[nb] = cell
                serial += 1
                heapq.heappush(frontier, (new_cost + h(nb), serial, nb))
    return [], len(closed)


def line_is_free(blocked, a, b):
    """True when the straight cell line a -> b crosses no blocked cell.

    Both the Bresenham cells and their orthogonal neighbours along the line are
    checked, so the shortcut cannot slip diagonally between two blocked cells.
    """
    (r0, c0), (r1, c1) = a, b
    dr, dc = abs(r1 - r0), abs(c1 - c0)
    sr, sc = (1 if r1 > r0 else -1), (1 if c1 > c0 else -1)
    err, r, c = dc - dr, r0, c0
    while True:
        if blocked[r, c]:
            return False
        if (r, c) == (r1, c1):
            return True
        e2 = 2 * err
        nr, nc = r, c
        if e2 > -dr:
            err -= dr
            nc += sc
        if e2 < dc:
            err += dc
            nr += sr
        if nr != r and nc != c and (blocked[nr, c] or blocked[r, nc]):
            return False
        r, c = nr, nc


def shorten_path(blocked, cells, safe=None):
    """Greedy line-of-sight shortcutting.  Keeps start and goal.

    ``safe`` is an optional, more heavily inflated copy of ``blocked``.  A shortcut
    must be free in both, so long diagonals never graze a door frame.
    """
    if len(cells) <= 2:
        return list(cells)

    def free(a, b):
        return line_is_free(blocked, a, b) and (safe is None or line_is_free(safe, a, b))

    out, i = [cells[0]], 0
    while i < len(cells) - 1:
        j = len(cells) - 1
        while j > i + 1 and not free(cells[i], cells[j]):
            j -= 1
        out.append(cells[j])
        i = j
    return out


def resample(points_xy, spacing=0.05):
    """Insert points along each segment so consecutive points are <= spacing apart."""
    pts = np.asarray(points_xy, dtype=float)
    if len(pts) < 2:
        return pts
    out = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.ceil(math.hypot(*(b - a)) / spacing)))
        for k in range(1, n + 1):
            out.append(a + (b - a) * k / n)
    return np.array(out)
