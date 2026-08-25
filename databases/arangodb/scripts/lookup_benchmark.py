import json
import statistics
import time

from databases.arangodb.connection import db


START_NODES_FILE = "data/benchmark/benchmark_start_nodes.json"
RESULT_FILE = "results/arangodb/arangodb_lookup.json"

ITERATIONS = 100
WARMUP_ITERATIONS = 20

COLLECTION = "users"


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
# Point lookup
# --------------------------------------------------

def point_lookup(node_id):

    cursor = db.aql.execute(
        """
        FOR u IN users
            FILTER u.nodeId == @node_id
            RETURN u.nodeId
        """,
        bind_vars={
            "node_id": node_id
        }
    )

    list(cursor)


# --------------------------------------------------
# Indexed lookup
# --------------------------------------------------

def indexed_lookup(node_id):

    cursor = db.aql.execute(
        """
        FOR u IN users
            FILTER u.nodeId == @node_id
            RETURN u.nodeId
        """,
        bind_vars={
            "node_id": node_id
        }
    )

    list(cursor)


# --------------------------------------------------
# Benchmark runner
# --------------------------------------------------

def run_benchmark(
    name,
    function,
    start_nodes
):

    print(
        f"\n========== {name} =========="
    )

    print(
        f"Running {WARMUP_ITERATIONS} warm-up iterations..."
    )

    for i in range(WARMUP_ITERATIONS):

        node_id = start_nodes[
            i % len(start_nodes)
        ]

        function(node_id)

    print("Warm-up completed.")

    print(
        f"Running {ITERATIONS} measured iterations..."
    )

    latencies = []

    for i in range(ITERATIONS):

        node_id = start_nodes[
            i % len(start_nodes)
        ]

        start = time.perf_counter()

        function(node_id)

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

    point_result = run_benchmark(
        "POINT_LOOKUP",
        point_lookup,
        start_nodes
    )

    indexed_result = run_benchmark(
        "INDEXED_LOOKUP",
        indexed_lookup,
        start_nodes
    )

    output = {

        "database": "arangodb",

        "workload": "lookup",

        "iterations": ITERATIONS,

        "warmup_iterations": WARMUP_ITERATIONS,

        "point_lookup": point_result,

        "indexed_lookup": indexed_result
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