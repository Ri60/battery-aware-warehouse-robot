import argparse

from experiments.runner import (
    run_single_instance,
    write_results_to_csv,
)

from experiments.suite import summarize_by_factor


def run_scalability(sizes, seeds):
    all_results = []

    for size in sizes:
        charger_count = max(3, int(size * size * 0.15))

        print(f"\nTesting {size}x{size}", flush=True)
        print(f"Grid cells: {size * size}", flush=True)
        print(f"Chargers: {charger_count}", flush=True)

        for seed in range(seeds):
            print(
                f"Seed {seed + 1}/{seeds}",
                flush=True,
            )

            results = run_single_instance(
                seed=seed,
                rows=size,
                cols=size,
                obstacle_density=0.15,
                charger_count=charger_count,
                battery_capacity=12,
                initial_battery=12,
                min_movement_time=1,
                max_movement_time=5,
                ensure_solution=False,
            )

            all_results.extend(results)

            for result in results:
                print(
                    f"{result['algorithm']}: "
                    f"success={result['success']}, "
                    f"cost={result['total_cost']}, "
                    f"nodes={result['nodes_expanded']}, "
                    f"time={result['execution_time_ms']:.2f} ms",
                    flush=True,
                )

            output = (
                "results/scalability_"
                + "_".join(map(str, sizes))
                + f"_seeds{seeds}.csv"
            )

            write_results_to_csv(all_results, output)

    summary_results = [
        dict(result, factor_value=result["rows"])
        for result in all_results
    ]

    summarize_by_factor(summary_results)

    print(f"\nResults saved to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=[8, 20, 50, 100, 200],
    )

    parser.add_argument(
        "--seeds",
        type=int,
        default=3,
    )

    args = parser.parse_args()

    if min(args.sizes) < 2 or args.seeds < 1:
        parser.error("Sizes must be >= 2 and seeds >= 1.")

    run_scalability(args.sizes, args.seeds)
