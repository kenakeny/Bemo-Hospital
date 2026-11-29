
import heapq


def search(blocked, start, goal, algorithm="astar", penalty=None):
    """
    A* / Dijkstra pathfinding with optional wall-clearance penalties.

    Returns:
        path: list of (row, column) cells
        expanded: number of expanded cells
    """

    rows, cols = blocked.shape
    start = tuple(start)
    goal = tuple(goal)

    if algorithm not in ("astar", "dijkstra"):
        raise ValueError(f"Unknown algorithm: {algorithm}")

    # Check penalty grid dimensions
    if penalty is not None and penalty.shape != blocked.shape:
        raise ValueError(
            f"Penalty shape {penalty.shape} does not match "
            f"blocked grid shape {blocked.shape}"
        )

    # Start and goal must be inside the grid and free
    for cell in (start, goal):
        r, c = cell

        if not (0 <= r < rows and 0 <= c < cols):
            raise ValueError("Start or goal is outside the map")

        if blocked[r, c]:
            raise ValueError("Start or goal is blocked")

    # Manhattan heuristic for A*, zero for Dijkstra
    def h(cell):
        if algorithm == "dijkstra":
            return 0.0

        return (
            abs(cell[0] - goal[0])
            + abs(cell[1] - goal[1])
        )

    cost = {start: 0.0}
    parent = {start: start}
    closed = set()

    serial = 0
    frontier = [(h(start), serial, start)]

    # Four-directional movement
    directions = (
        (-1, 0),
        (1, 0),
        (0, -1),
        (0, 1),
    )

    while frontier:
        _, _, cell = heapq.heappop(frontier)

        if cell in closed:
            continue

        closed.add(cell)

        # Goal reached: reconstruct path
        if cell == goal:
            path = [goal]

            while path[-1] != start:
                path.append(parent[path[-1]])

            path.reverse()
            return path, len(closed)

        # Explore neighbouring cells
        for dr, dc in directions:
            nr = cell[0] + dr
            nc = cell[1] + dc

            # Check grid boundaries BEFORE accessing arrays
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue

            nb = (nr, nc)

            # Skip walls and expanded cells
            if blocked[nr, nc] or nb in closed:
                continue

            # Additional traversal cost near walls
            extra_cost = 0.0

            if penalty is not None:
                extra_cost = float(penalty[nr, nc])

                if not (0.0 <= extra_cost < float("inf")):
                    raise ValueError(
                        f"Invalid penalty at cell {nb}: {extra_cost}"
                    )

            # Base movement cost + wall penalty
            new_cost = cost[cell] + 1.0 + extra_cost

            if new_cost < cost.get(nb, float("inf")):
                cost[nb] = new_cost
                parent[nb] = cell

                serial += 1

                priority = new_cost + h(nb)

                heapq.heappush(
                    frontier,
                    (priority, serial, nb)
                )

    # No valid route found
    return [], len(closed)
