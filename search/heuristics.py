def manhattan_distance(position, goal):
    row1, col1 = position
    row2, col2 = goal
    return abs(row1 - row2) + abs(col1 - col2)


def minimum_movement_time(warehouse):
    if not hasattr(warehouse, "_cached_min_movement_time"):
        minimum = None

        for row in range(warehouse.rows):
            for col in range(warehouse.cols):
                if not warehouse.valid_position(row, col):
                    continue

                current = (row, col)

                for neighbor in warehouse.get_neighbors(row, col):
                    cost = warehouse.get_movement_time(
                        current, neighbor
                    )

                    if minimum is None or cost < minimum:
                        minimum = cost

        warehouse._cached_min_movement_time = (
            minimum if minimum is not None else 1
        )

    return warehouse._cached_min_movement_time


def zero_heuristic(state, warehouse):
    return 0


def half_manhattan_heuristic(state, warehouse):
    distance = manhattan_distance(
        state.position, warehouse.goal
    )
    return 0.5 * distance * minimum_movement_time(warehouse)


def primary_heuristic(state, warehouse):
    distance = manhattan_distance(
        state.position, warehouse.goal
    )
    return distance * minimum_movement_time(warehouse)


def battery_aware_heuristic(state, warehouse):
    from config import (
        BATTERY_COST_PER_MOVE,
        CHARGING_TIME_PER_UNIT,
    )

    distance = manhattan_distance(
        state.position, warehouse.goal
    )

    movement_bound = (
        distance * minimum_movement_time(warehouse)
    )

    required_energy = (
        distance * BATTERY_COST_PER_MOVE
    )

    charging_bound = (
        max(0, required_energy - state.battery)
        * CHARGING_TIME_PER_UNIT
    )

    return movement_bound + charging_bound


def reverse_dijkstra_distances(warehouse):
    import heapq

    if hasattr(warehouse, "_cached_goal_distances"):
        return warehouse._cached_goal_distances

    distances = {warehouse.goal: 0}
    frontier = [(0, warehouse.goal)]

    while frontier:
        cost, current = heapq.heappop(frontier)

        if cost != distances.get(current):
            continue

        for neighbor in warehouse.get_neighbors(*current):
            edge_cost = warehouse.get_movement_time(
                neighbor, current
            )

            new_cost = cost + edge_cost

            if new_cost < distances.get(
                neighbor, float("inf")
            ):
                distances[neighbor] = new_cost

                heapq.heappush(
                    frontier,
                    (new_cost, neighbor),
                )

    warehouse._cached_goal_distances = distances

    return distances


def weighted_battery_heuristic(state, warehouse):
    from config import (
        BATTERY_COST_PER_MOVE,
        CHARGING_TIME_PER_UNIT,
    )

    distances = reverse_dijkstra_distances(warehouse)

    movement_bound = distances.get(
        state.position, float("inf")
    )

    distance = manhattan_distance(
        state.position, warehouse.goal
    )

    required_energy = (
        distance * BATTERY_COST_PER_MOVE
    )

    charging_bound = (
        max(0, required_energy - state.battery)
        * CHARGING_TIME_PER_UNIT
    )

    return movement_bound + charging_bound
