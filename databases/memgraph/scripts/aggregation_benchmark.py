import json
import statistics
import time

from databases.memgraph.connection import connection


START_NODES_FILE = "data/benchmark/benchmark_start_nodes.json"
RESULT_FILE = "results/memgraph/memgraph_aggregation.json"

WARMUP_ITERATIONS = 20
MEASURED_ITERATIONS = 100


# --------------------------------------------------
# Load benchmark start nodes
# --------------------------------------------------

def load_start_nodes():

    with open(START_NODES_FILE) as file:
        return json.load(file)


# --------------------------------------------------
# Aggregation query
# --------------------------------------------------

QUERY = """
    MATCH (start:User {nodeId: $node_id})
          -[:VOTED_FOR]->
          (neighbor)

    RETURN count(neighbor) AS neighbor_count
"""


# --------------------------------------------------
# Execute aggregation
# --------------------------------------------------

def execute_aggregation(cursor, node_id):

    cursor.execute(
        QUERY,
        {
            "node_id": node_id
        }
    )

    result = cursor.fetchone()

    return result[0]


# --------------------------------------------------
# Main benchmark
# --------------------------------------------------

def main():

    start_nodes = load_start_nodes()

    print(
        f"Loaded {len(start_nodes)} benchmark start nodes."
    )

    cursor = connection.cursor()

    try:

        # --------------------------------------------------
        # Warm-up
        # --------------------------------------------------

        print("\nRunning warm-up...")

        for i in range(WARMUP_ITERATIONS):

            node_id = start_nodes[
                i % len(start_nodes)
            ]

            execute_aggregation(
                cursor,
                node_id
            )

        print("Warm-up completed.")

        # --------------------------------------------------
        # Measurement
        # --------------------------------------------------

        print(
            "\nRunning measured aggregation queries..."
        )

        latencies = []

        measurements = []

        for i in range(MEASURED_ITERATIONS):

            node_id = start_nodes[
                i % len(start_nodes)
            ]

            start = time.perf_counter()

            result_count = execute_aggregation(
                cursor,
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

        min_latency = min(latencies)
        max_latency = max(latencies)

        # --------------------------------------------------
        # Print result
        # --------------------------------------------------

        print(
            "\n========== AGGREGATION RESULT =========="
        )

        print(
            f"Iterations: {MEASURED_ITERATIONS}"
        )

        print(
            f"p50:        {p50:.4f} ms"
        )

        print(
            f"p95:        {p95:.4f} ms"
        )

        print(
            f"Mean:       {mean:.4f} ms"
        )

        print(
            f"Min:        {min_latency:.4f} ms"
        )

        print(
            f"Max:        {max_latency:.4f} ms"
        )

        # --------------------------------------------------
        # Save result
        # --------------------------------------------------

        output = {
            "database": "memgraph",
            "workload": "aggregation",

            "iterations": MEASURED_ITERATIONS,

            "p50_ms": p50,
            "p95_ms": p95,

            "mean_ms": mean,
            "min_ms": min_latency,
            "max_ms": max_latency,

            "measurements": measurements
        }

        with open(RESULT_FILE, "w") as file:

            json.dump(
                output,
                file,
                indent=4
            )

        print(
            f"\n✅ Results saved to {RESULT_FILE}"
        )

    finally:

        cursor.close()


if __name__ == "__main__":

    try:
        main()

    finally:
        connection.close()