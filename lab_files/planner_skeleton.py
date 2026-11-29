import heapq


def search(blocked, start, goal, algorithm="astar"):
    # Return (path_as_row_column_pairs, number_of_expanded_cells).
    rows, cols = blocked.shape

    # 1. Start and goal must be inside the grid and free.
    for cell in (start, goal):
        if not (0 <= cell[0] < rows and 0 <= cell[1] < cols) or blocked[cell]:
            raise ValueError("start and goal must be free cells")

    # 2. Estimate of the cost still to go (the heuristic).
    def h(cell):
        if algorithm != "astar":
            return 0  # no estimate: this makes the search Dijkstra
        return abs(cell[0] - goal[0]) + abs(cell[1] - goal[1])  # Manhattan

    cost = {start: 0}         # cheapest known cost from the start to each cell (g)
    parent = {start: start}   # the cell each cell was reached from
    closed = set()            # cells that are already expanded
    serial = 0                # tie-breaker so equal priorities pop in order
    frontier = [(h(start), serial, start)]  # entries are (f, serial, cell)

    while frontier:
        _, _, cell = heapq.heappop(frontier)
        if cell in closed:
            continue          # an older, worse entry for a finished cell
        closed.add(cell)

        # 3. Stop when the goal is EXPANDED, then walk the parents back.
        if cell == goal:
            path = [goal]
            while path[-1] != start:
                path.append(parent[path[-1]])
            return path[::-1], len(closed)

        # 4. Look at the four neighbours: up, down, left, right.
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nb = (cell[0] + dr, cell[1] + dc)
            if not (0 <= nb[0] < rows and 0 <= nb[1] < cols):
                continue
            if blocked[nb] or nb in closed:
                continue
            new_cost = cost[cell] + 1
            if new_cost < cost.get(nb, float("inf")):
                cost[nb] = new_cost
                parent[nb] = cell
                serial += 1
                heapq.heappush(frontier, (new_cost + h(nb), serial, nb))

    return [], len(closed)    # the frontier ran dry: there is no route
