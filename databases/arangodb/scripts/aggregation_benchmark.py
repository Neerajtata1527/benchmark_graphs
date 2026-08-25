import json
import statistics
import time

from databases.arangodb.connection import db


RESULT_FILE = "results/arangodb/arangodb_aggregation.json"

ITERATIONS = 100
WARMUP_ITERATIONS = 20


def execute_aggregation():

    cursor = db.aql.execute(
        """
        FOR u IN users
            COLLECT WITH COUNT INTO total
            RETURN total
        """
    )

    list(cursor)


def percentile(values, p):

    return statistics.quantiles(
        values,
        n=100,
        method="inclusive"
    )[p - 1]


def main():

    print("========== ARANGODB AGGREGATION ==========")

    print("Running warm-up...")

    for _ in range(WARMUP_ITERATIONS):
        execute_aggregation()

    print("Warm-up completed.")

    print(
        "\nRunning measured aggregation queries..."
    )

    latencies = []

    for _ in range(ITERATIONS):

        start = time.perf_counter()

        execute_aggregation()

        end = time.perf_counter()

        latencies.append(
            (end - start) * 1000
        )

    p50 = percentile(latencies, 50)
    p95 = percentile(latencies, 95)
    mean = statistics.mean(latencies)
    minimum = min(latencies)
    maximum = max(latencies)

    print(
        "\n========== AGGREGATION RESULT =========="
    )

    print(f"Iterations: {ITERATIONS}")
    print(f"p50:        {p50:.4f} ms")
    print(f"p95:        {p95:.4f} ms")
    print(f"Mean:       {mean:.4f} ms")
    print(f"Min:        {minimum:.4f} ms")
    print(f"Max:        {maximum:.4f} ms")

    output = {
        "database": "arangodb",
        "workload": "aggregation",
        "iterations": ITERATIONS,
        "warmup_iterations": WARMUP_ITERATIONS,
        "p50_ms": p50,
        "p95_ms": p95,
        "mean_ms": mean,
        "min_ms": minimum,
        "max_ms": maximum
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


if __name__ == "__main__":
    main()