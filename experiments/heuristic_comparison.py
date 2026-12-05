import argparse
import csv
import os
from functools import partial

from warehouse.generator import generate_warehouse
from search.ucs import uniform_cost_search
from search.astar import a_star_search

from search.heuristics import (
    primary_heuristic,
    battery_aware_heuristic,
    weighted_battery_heuristic,
)

from experiments.metrics import measure_algorithm


ALGORITHMS = [
    ("UCS", uniform_cost_search),
    (
        "A* Manhattan",
        partial(
            a_star_search,
            heuristic_function=primary_heuristic,
        ),
    ),
    (
        "A* Battery-Aware",
        partial(
            a_star_search,
            heuristic_function=battery_aware_heuristic,
        ),
    ),
    (
        "A* Weighted Battery-Aware",
        partial(
            a_star_search,
            heuristic_function=weighted_battery_heuristic,
        ),
    ),
]


def run_comparison(sizes, seeds, min_cost=1, max_cost=5):
    os.makedirs("results", exist_ok=True)

    output_file = (
        "results/heuristic_comparison_"
        + "_".join(map(str, sizes))
        + f"_cost{min_cost}-{max_cost}_seeds{seeds}.csv"
    )

    fields = [
        "size",
        "seed",
        "algorithm",
        "success",
        "total_cost",
        "nodes_expanded",
        "execution_time_ms",
        "charging_stops",
        "moves",
        "suboptimality_ratio",
        "node_reduction_percent",
    ]

    with open(
        output_file,
        "w",
        newline="",
        encoding="utf-8",
    ) as csv_file:

        writer = csv.DictWriter(
            csv_file,
            fieldnames=fields,
        )

        writer.writeheader()

        for size in sizes:
            print(f"\nTesting {size}x{size}", flush=True)

            for seed in range(seeds):
                print(f"\nSeed {seed}", flush=True)

                baseline_cost = None
                baseline_nodes = None
                baseline_success = None

                for name, algorithm in ALGORITHMS:
                    warehouse = generate_warehouse(
                        rows=size,
                        cols=size,
                        obstacle_density=0.15,
                        charger_count=max(
                            3, int(size * size * 0.15)
                        ),
                        battery_capacity=12,
                        initial_battery=12,
                        min_movement_time=min_cost,
                        max_movement_time=max_cost,
                        seed=seed,
                        start=(0, 0),
                        goal=(size - 1, size - 1),
                        ensure_solution=False,
                    )

                    result = measure_algorithm(
                        name,
                        algorithm,
                        warehouse,
                    )

                    if name == "UCS":
                        baseline_cost = result["total_cost"]
                        baseline_nodes = result["nodes_expanded"]
                        baseline_success = result["success"]

                    else:
                        assert (
                            result["success"]
                            == baseline_success
                        ), f"Success mismatch: {name}"

                        assert (
                            result["total_cost"]
                            == baseline_cost
                        ), f"Cost mismatch: {name}"

                    ratio = None

                    if result["success"] and baseline_cost:
                        ratio = (
                            result["total_cost"]
                            / baseline_cost
                        )

                    reduction = None

                    if baseline_nodes:
                        reduction = 100 * (
                            1 - result["nodes_expanded"]
                            / baseline_nodes
                        )

                    row = {
                        "size": size,
                        "seed": seed,
                        "algorithm": name,
                        "success": result["success"],
                        "total_cost": result["total_cost"],
                        "nodes_expanded": result["nodes_expanded"],
                        "execution_time_ms": result[
                            "execution_time_ms"
                        ],
                        "charging_stops": result["charging_stops"],
                        "moves": result["moves"],
                        "suboptimality_ratio": ratio,
                        "node_reduction_percent": reduction,
                    }

                    writer.writerow(row)
                    csv_file.flush()

                    print(
                        f"{name}: "
                        f"success={result['success']}, "
                        f"cost={result['total_cost']}, "
                        f"nodes={result['nodes_expanded']}, "
                        f"time={result['execution_time_ms']:.2f} ms, "
                        f"reduction={reduction:.2f}%",
                        flush=True,
                    )

                    del result
                    del warehouse

    print(f"\nResults saved to {output_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=[8, 20, 50],
    )

    parser.add_argument(
        "--seeds",
        type=int,
        default=3,
    )

    parser.add_argument("--min-cost", type=int, default=1)
    parser.add_argument("--max-cost", type=int, default=5)

    args = parser.parse_args()

    if args.min_cost < 1 or args.max_cost < args.min_cost:
        parser.error("Invalid movement cost range.")

    if min(args.sizes) < 2 or args.seeds < 1:
        parser.error("Sizes must be >= 2 and seeds >= 1.")

    run_comparison(args.sizes, args.seeds, args.min_cost, args.max_cost)
