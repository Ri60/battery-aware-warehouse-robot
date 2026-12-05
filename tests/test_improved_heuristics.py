import pytest

from warehouse.grid import Warehouse
from warehouse.state import State
from warehouse.generator import generate_warehouse

from search.ucs import uniform_cost_search
from search.astar import a_star_search

from search.heuristics import (
    primary_heuristic,
    battery_aware_heuristic,
    weighted_battery_heuristic,
    minimum_movement_time,
)


HEURISTICS = [
    primary_heuristic,
    battery_aware_heuristic,
    weighted_battery_heuristic,
]


def test_heuristics_zero_at_goal():
    warehouse = Warehouse(
        rows=5,
        cols=5,
        start=(0, 0),
        goal=(4, 4),
        battery_capacity=12,
    )

    state = State(row=4, col=4, battery=0)

    for heuristic in HEURISTICS:
        assert heuristic(state, warehouse) == 0


def test_battery_charging_lower_bound():
    warehouse = Warehouse(
        rows=5,
        cols=5,
        start=(0, 0),
        goal=(4, 4),
        battery_capacity=12,
    )

    state = State(row=0, col=0, battery=3)

    assert primary_heuristic(state, warehouse) == 8
    assert battery_aware_heuristic(state, warehouse) == 13


def test_weighted_edge_costs():
    warehouse = Warehouse(
        rows=1,
        cols=3,
        start=(0, 0),
        goal=(0, 2),
        battery_capacity=12,
        edge_costs={
            ((0, 0), (0, 1)): 2,
            ((0, 1), (0, 2)): 5,
        },
    )

    state = State(row=0, col=0, battery=12)

    assert primary_heuristic(state, warehouse) == 4
    assert weighted_battery_heuristic(state, warehouse) == 7


def test_obstacle_aware_distance():
    warehouse = Warehouse(
        rows=3,
        cols=3,
        start=(0, 0),
        goal=(0, 2),
        blocked_cells={(0, 1)},
        battery_capacity=12,
    )

    state = State(row=0, col=0, battery=12)

    assert primary_heuristic(state, warehouse) == 2
    assert weighted_battery_heuristic(state, warehouse) == 4


def test_missing_edge_cost_defaults_to_one():
    warehouse = Warehouse(
        rows=2,
        cols=2,
        start=(0, 0),
        goal=(1, 1),
        edge_costs={
            ((0, 0), (0, 1)): 5,
        },
    )

    assert minimum_movement_time(warehouse) == 1


@pytest.mark.parametrize("seed", range(10))
def test_improved_heuristics_match_ucs(seed):
    warehouse = generate_warehouse(
        rows=8,
        cols=8,
        obstacle_density=0.15,
        charger_count=9,
        battery_capacity=12,
        initial_battery=12,
        min_movement_time=1,
        max_movement_time=5,
        seed=seed,
        start=(0, 0),
        goal=(7, 7),
        ensure_solution=False,
    )

    baseline = uniform_cost_search(warehouse)

    for heuristic in HEURISTICS:
        result = a_star_search(
            warehouse,
            heuristic_function=heuristic,
        )

        assert result["success"] == baseline["success"]
        assert result["total_cost"] == baseline["total_cost"]
