import csv
from pathlib import Path
from statistics import mean, stdev

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


RESULTS = Path("results")
OUTPUT = RESULTS / "final_charts"

ALGORITHMS = [
    "UCS",
    "A* Manhattan",
    "A* Battery-Aware",
    "A* Weighted Battery-Aware",
]

COLORS = ["#64748b", "#2563eb", "#f59e0b", "#059669"]
MARKERS = ["o", "s", "^", "D"]
STYLES = ["-", "--", "-.", "-"]

SIZES = [8, 20, 50, 100, 200, 300]

COST_RANGES = [
    "1-1",
    "1-5",
    "1-10",
    "2-4",
    "3-3",
    "3-7",
]


def read_csv(filename):
    with (RESULTS / filename).open(
        newline="", encoding="utf-8-sig"
    ) as file:
        return list(csv.DictReader(file))


def successful(row):
    return row["success"].lower() == "true"


def summarize(rows, factor):
    summaries = []

    baseline = [
        row for row in rows
        if row["algorithm"] == "UCS" and successful(row)
    ]

    baseline_nodes = mean(
        float(row["nodes_expanded"]) for row in baseline
    )

    baseline_time = mean(
        float(row["execution_time_ms"]) for row in baseline
    )

    for algorithm in ALGORITHMS:
        matching = [
            row for row in rows
            if row["algorithm"] == algorithm
        ]

        solved = [
            row for row in matching
            if successful(row)
        ]

        nodes = [
            float(row["nodes_expanded"]) for row in solved
        ]

        times = [
            float(row["execution_time_ms"]) for row in solved
        ]

        costs = [
            float(row["total_cost"]) for row in solved
        ]

        reductions = [
            float(row["node_reduction_percent"])
            for row in solved
        ]

        summaries.append({
            "factor": factor,
            "algorithm": algorithm,
            "instances": len(matching),
            "successful": len(solved),
            "failed": len(matching) - len(solved),
            "success_rate_percent":
                100 * len(solved) / len(matching),
            "mean_solution_cost": mean(costs),
            "mean_nodes": mean(nodes),
            "std_nodes": stdev(nodes) if len(nodes) > 1 else 0,
            "mean_runtime_ms": mean(times),
            "std_runtime_ms":
                stdev(times) if len(times) > 1 else 0,
            "mean_paired_node_reduction_percent":
                mean(reductions),
            "node_reduction_from_means_percent":
                100 * (1 - mean(nodes) / baseline_nodes),
            "runtime_speedup_vs_ucs":
                baseline_time / mean(times),
        })

    return summaries


def write_summary(rows, filename):
    path = RESULTS / filename

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file, fieldnames=list(rows[0].keys())
        )
        writer.writeheader()

        for row in rows:
            writer.writerow({
                key: round(value, 6)
                if isinstance(value, float) else value
                for key, value in row.items()
            })

    print("Saved:", path)


def save_chart(fig, filename):
    path = OUTPUT / filename
    fig.tight_layout()
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Saved:", path)


def line_chart(
    summaries, factors, metric, title,
    ylabel, filename, log_scale=False,
    reduction=False
):
    fig, ax = plt.subplots(figsize=(10, 6))

    for index, algorithm in enumerate(ALGORITHMS):
        if reduction and algorithm == "UCS":
            continue

        values = [
            next(
                row[metric] for row in summaries
                if row["factor"] == factor
                and row["algorithm"] == algorithm
            )
            for factor in factors
        ]

        ax.plot(
            factors,
            values,
            color=COLORS[index],
            marker=MARKERS[index],
            linestyle=STYLES[index],
            linewidth=2,
            markersize=7,
            label=algorithm,
        )

    if log_scale:
        ax.set_yscale("log")

    if reduction:
        ax.set_ylim(0, 105)

    ax.set_xticks(factors)
    ax.set_xticklabels([f"{s}x{s}" for s in factors], rotation=30, ha="right")
    ax.set_xlabel("Warehouse grid size")
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontweight="bold")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend()

    fig.text(
        0.5, 0.01,
        "Successful instances only; 20 seeds for 8-50, "
        "10 seeds for 100-300.",
        ha="center", fontsize=9
    )

    fig.subplots_adjust(bottom=0.14)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save_chart(fig, filename)


def cost_chart(
    summaries, metric, title,
    ylabel, filename, reduction=False
):
    fig, ax = plt.subplots(figsize=(11, 6))

    algorithms = ALGORITHMS[1:] if reduction else ALGORITHMS
    width = 0.8 / len(algorithms)
    positions = list(range(len(COST_RANGES)))

    for index, algorithm in enumerate(algorithms):
        values = [
            next(
                row[metric] for row in summaries
                if row["factor"] == cost_range
                and row["algorithm"] == algorithm
            )
            for cost_range in COST_RANGES
        ]

        offsets = [
            position + (
                index - (len(algorithms) - 1) / 2
            ) * width
            for position in positions
        ]

        ax.bar(
            offsets,
            values,
            width=width,
            color=COLORS[ALGORITHMS.index(algorithm)],
            label=algorithm,
        )

    ax.set_xticks(positions)
    ax.set_xticklabels(COST_RANGES)
    ax.set_xlabel("Movement-time cost range")
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)
    ax.legend()

    if reduction:
        ax.set_ylim(0, 105)

    fig.text(
        0.5, 0.01,
        "20x20 warehouse; 20 seeds per range; "
        "successful instances only.",
        ha="center", fontsize=9
    )

    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save_chart(fig, filename)


def success_chart(summaries):
    baseline = [
        row for row in summaries
        if row["algorithm"] == "UCS"
    ]

    labels = [
        f'{row["factor"]}x{row["factor"]}'
        for row in baseline
    ]

    rates = [
        row["success_rate_percent"]
        for row in baseline
    ]

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.bar(labels, rates, color="#2563eb")

    for bar, row in zip(bars, baseline):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1,
            f'{row["successful"]}/{row["instances"]}',
            ha="center",
            fontweight="bold",
        )

    ax.set_ylim(0, 110)
    ax.set_xlabel("Warehouse grid size")
    ax.set_ylabel("Success rate (%)")
    ax.set_title(
        "Warehouse Delivery Success Rate",
        fontweight="bold"
    )
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)

    ax.text(
        0.5, -0.15,
        "All four algorithms had identical success status.",
        transform=ax.transAxes,
        ha="center",
        fontsize=9,
    )

    save_chart(fig, "06_scalability_success_rate.png")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)

    plt.rcParams.update({
        "font.size": 11,
        "axes.titlesize": 15,
        "axes.labelsize": 12,
        "legend.fontsize": 10,
    })

    small_rows = read_csv(
        "heuristic_comparison_8_50_cost1-5_seeds20.csv"
    )

    scalability_data = {
        8: [
            row for row in small_rows
            if int(row["size"]) == 8
        ],
        20: read_csv(
            "heuristic_comparison_20_cost1-5_seeds20.csv"
        ),
        50: [
            row for row in small_rows
            if int(row["size"]) == 50
        ],
    }

    for size in [100, 200, 300]:
        scalability_data[size] = read_csv(
            f"heuristic_comparison_{size}"
            "_cost1-5_seeds10.csv"
        )

    scalability_summary = []

    for size in SIZES:
        scalability_summary.extend(
            summarize(scalability_data[size], size)
        )

    cost_summary = []

    for cost_range in COST_RANGES:
        rows = read_csv(
            f"heuristic_comparison_20"
            f"_cost{cost_range}_seeds20.csv"
        )

        cost_summary.extend(
            summarize(rows, cost_range)
        )

    write_summary(
        scalability_summary,
        "final_scalability_summary.csv"
    )

    write_summary(
        cost_summary,
        "final_movement_cost_summary.csv"
    )

    line_chart(
        scalability_summary, SIZES,
        "mean_nodes",
        "Search Effort vs Warehouse Size",
        "Mean search states expanded (log scale)",
        "01_scalability_nodes.png",
        log_scale=True,
    )

    line_chart(
        scalability_summary, SIZES,
        "mean_runtime_ms",
        "Execution Time vs Warehouse Size",
        "Mean execution time (ms, log scale)",
        "02_scalability_runtime.png",
        log_scale=True,
    )

    line_chart(
        scalability_summary, SIZES,
        "mean_paired_node_reduction_percent",
        "Search-State Reduction vs Warehouse Size",
        "Mean node reduction vs UCS (%)",
        "03_scalability_node_reduction.png",
        reduction=True,
    )

    cost_chart(
        cost_summary,
        "mean_paired_node_reduction_percent",
        "Heuristic Effectiveness vs Movement Cost",
        "Mean node reduction vs UCS (%)",
        "04_movement_cost_node_reduction.png",
        reduction=True,
    )

    cost_chart(
        cost_summary,
        "mean_runtime_ms",
        "Execution Time vs Movement Cost",
        "Mean execution time (ms)",
        "05_movement_cost_runtime.png",
    )

    success_chart(scalability_summary)

    print("\nFINAL SCALABILITY SUMMARY")

    for row in scalability_summary:
        if row["algorithm"] == "A* Weighted Battery-Aware":
            print(
                f'{row["factor"]}x{row["factor"]}: '
                f'success={row["successful"]}/{row["instances"]}, '
                f'mean nodes={row["mean_nodes"]:.2f}, '
                f'mean runtime={row["mean_runtime_ms"]:.2f} ms, '
                f'node reduction='
                f'{row["mean_paired_node_reduction_percent"]:.2f}%, '
                f'speedup={row["runtime_speedup_vs_ucs"]:.2f}x'
            )

    print("\nFINAL MOVEMENT COST SUMMARY")

    for row in cost_summary:
        if row["algorithm"] == "A* Weighted Battery-Aware":
            print(
                f'Cost {row["factor"]}: '
                f'node reduction='
                f'{row["mean_paired_node_reduction_percent"]:.2f}%, '
                f'speedup={row["runtime_speedup_vs_ucs"]:.2f}x'
            )

    print("\nAll final charts and summaries generated.")


if __name__ == "__main__":
    main()
