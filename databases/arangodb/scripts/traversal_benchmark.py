import json
import statistics
import time

from databases.arangodb.connection import db


START_NODES_FILE = "data/benchmark/benchmark_start_nodes.json"
RESULT_FILE = "results/arangodb/arangodb_traversal.json"

ITERATIONS = 50
WARMUP_ITERATIONS = 10

START_VERTEX_COLLECTION = "users"
EDGE_COLLECTION = "voted_for"


# --------------------------------------------------
# Load benchmark start nodes
# --------------------------------------------------

def load_start_nodes():

    with open(START_NODES_FILE) as file:
        return json.load(file)


# --------------------------------------------------
# Percentile
# --------------------------------------------------

def percentile(values, p):

    return statistics.quantiles(
        values,
        n=100,
        method="inclusive"
    )[p - 1]


# --------------------------------------------------
# Traversal
# --------------------------------------------------

def execute_traversal(node_id, hops):

    start_vertex = (
        f"{START_VERTEX_COLLECTION}/{node_id}"
    )

    cursor = db.aql.execute(
        f"""
        FOR v, e, p IN 1..{hops}
            ANY @start_vertex
            {EDGE_COLLECTION}
            COLLECT WITH COUNT INTO total
            RETURN total
        """,
        bind_vars={
            "start_vertex": start_vertex
        }
    )

    list(cursor)

# --------------------------------------------------
# Benchmark one hop level
# --------------------------------------------------

def run_benchmark(
    hops,
    start_nodes
):

    print(
        f"\nRunning {hops}-hop benchmark..."
    )

    print(
        f"Running {WARMUP_ITERATIONS} warm-up iterations..."
    )

    for i in range(WARMUP_ITERATIONS):

        node_id = start_nodes[
            i % len(start_nodes)
        ]

        execute_traversal(
            node_id,
            hops
        )

    print("Warm-up completed.")

    latencies = []

    for i in range(ITERATIONS):

        node_id = start_nodes[
            i % len(start_nodes)
        ]

        start = time.perf_counter()

        execute_traversal(
            node_id,
            hops
        )

        end = time.perf_counter()

        latency_ms = (
            end - start
        ) * 1000

        latencies.append(
            latency_ms
        )

    p50 = percentile(
        latencies,
        50
    )

    p95 = percentile(
        latencies,
        95
    )

    mean = statistics.mean(
        latencies
    )

    minimum = min(
        latencies
    )

    maximum = max(
        latencies
    )

    print(
        f"p50:  {p50:.4f} ms"
    )

    print(
        f"p95:  {p95:.4f} ms"
    )

    print(
        f"mean: {mean:.4f} ms"
    )

    print(
        f"min:  {minimum:.4f} ms"
    )

    print(
        f"max:  {maximum:.4f} ms"
    )

    return {
        "p50_ms": p50,
        "p95_ms": p95,
        "mean_ms": mean,
        "min_ms": minimum,
        "max_ms": maximum
    }


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    start_nodes = load_start_nodes()

    print(
        f"Loaded {len(start_nodes)} "
        f"benchmark start nodes."
    )

    results = {}

    for hops in [1, 2, 3]:

        results[
            f"{hops}_hop"
        ] = run_benchmark(
            hops,
            start_nodes
        )

    output = {

        "database": "arangodb",

        "workload": "traversal",

        "iterations": ITERATIONS,

        "warmup_iterations": WARMUP_ITERATIONS,

        "results": results
    }

    with open(
        RESULT_FILE,
        "w"
    ) as file:

        json.dump(
            output,
            file,
            indent=4
        )

    print(
        f"\nResults saved to: {RESULT_FILE}"
    )


if __name__ == "__main__":

    main()