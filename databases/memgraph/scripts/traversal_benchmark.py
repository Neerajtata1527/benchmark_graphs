import json
import statistics
import time

from databases.memgraph.connection import connection


START_NODES_FILE = "data/benchmark/benchmark_start_nodes.json"
RESULT_FILE = "results/memgraph/memgraph_traversal.json"

WARMUP_ITERATIONS = 20
MEASURED_ITERATIONS = 100


# --------------------------------------------------
# Load benchmark start nodes
# --------------------------------------------------

def load_start_nodes():

    with open(START_NODES_FILE) as file:
        return json.load(file)


# --------------------------------------------------
# Traversal queries
# --------------------------------------------------

QUERIES = {

    "1_hop": """
        MATCH (start:User {nodeId: $node_id})
              -[:VOTED_FOR]-
              (neighbor)
        RETURN count(neighbor) AS count
    """,

    "2_hop": """
        MATCH (start:User {nodeId: $node_id})
              -[:VOTED_FOR]-
              (n1)
              -[:VOTED_FOR]-
              (n2)
        RETURN count(n2) AS count
    """,

    "3_hop": """
        MATCH (start:User {nodeId: $node_id})
              -[:VOTED_FOR]-
              (n1)
              -[:VOTED_FOR]-
              (n2)
              -[:VOTED_FOR]-
              (n3)
        RETURN count(n3) AS count
    """
}


# --------------------------------------------------
# Execute one traversal
# --------------------------------------------------

def execute_traversal(cursor, query, node_id):

    cursor.execute(
        query,
        {
            "node_id": node_id
        }
    )

    result = cursor.fetchone()

    return result[0]


# --------------------------------------------------
# Benchmark one traversal workload
# --------------------------------------------------

def benchmark_workload(
    cursor,
    workload_name,
    query,
    start_nodes
):

    print(
        f"\nRunning {workload_name.replace('_', '-')} benchmark..."
    )

    # --------------------------------------------------
    # Warm-up
    # --------------------------------------------------

    for i in range(WARMUP_ITERATIONS):

        node_id = start_nodes[
            i % len(start_nodes)
        ]

        execute_traversal(
            cursor,
            query,
            node_id
        )

    print("Warm-up completed.")

    # --------------------------------------------------
    # Measurement
    # --------------------------------------------------

    latencies = []
    measurements = []

    for i in range(MEASURED_ITERATIONS):

        node_id = start_nodes[
            i % len(start_nodes)
        ]

        start = time.perf_counter()

        result_count = execute_traversal(
            cursor,
            query,
            node_id
        )

        end = time.perf_counter()

        latency_ms = (
            end - start
        ) * 1000

        latencies.append(latency_ms)

        measurements.append({
            "start_node": node_id,
            "latency_ms": latency_ms,
            "result_count": result_count
        })

    # --------------------------------------------------
    # Statistics
    # --------------------------------------------------

    p50 = statistics.quantiles(
        latencies,
        n=100,
        method="inclusive"
    )[49]

    p95 = statistics.quantiles(
        latencies,
        n=100,
        method="inclusive"
    )[94]

    mean = statistics.mean(latencies)

    result = {
        "workload": workload_name,

        "warmup_iterations": WARMUP_ITERATIONS,
        "iterations": MEASURED_ITERATIONS,

        "p50_ms": p50,
        "p95_ms": p95,

        "mean_ms": mean,
        "min_ms": min(latencies),
        "max_ms": max(latencies),

        "measurements": measurements
    }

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
        f"min:  {min(latencies):.4f} ms"
    )

    print(
        f"max:  {max(latencies):.4f} ms"
    )

    return result


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    start_nodes = load_start_nodes()

    print(
        f"Loaded {len(start_nodes)} benchmark start nodes."
    )

    results = {}

    cursor = connection.cursor()

    try:

        for workload_name, query in QUERIES.items():

            results[workload_name] = benchmark_workload(
                cursor,
                workload_name,
                query,
                start_nodes
            )

    finally:

        cursor.close()

    # --------------------------------------------------
    # Save results
    # --------------------------------------------------

    output = {
        "database": "memgraph",
        "workload": "traversal",

        "indexed_properties": [
            "User.nodeId"
        ],

        "results": results
    }

    with open(RESULT_FILE, "w") as file:

        json.dump(
            output,
            file,
            indent=4
        )

    print(
        f"\nResults saved to: {RESULT_FILE}"
    )


# --------------------------------------------------
# Entry point
# --------------------------------------------------

if __name__ == "__main__":

    try:
        main()

    finally:
        connection.close()