import json
import time

import numpy as np

from databases.cognodb.connection import driver


START_NODES_FILE = "data/benchmark/benchmark_start_nodes.json"

WARMUP_ITERATIONS = 20


AGGREGATION_QUERY = """
    MATCH (u:User {nodeId: $start_id})
          -[:VOTED_FOR]->
          (v)
    RETURN count(v) AS vote_count 
""" #/


def load_start_nodes():

    with open(START_NODES_FILE) as file:
        return json.load(file)


def run_query(session, start_id):

    start = time.perf_counter()

    result = session.run(
        AGGREGATION_QUERY,
        start_id=start_id
    )

    record = result.single()

    end = time.perf_counter()

    latency_ms = (end - start) * 1000

    vote_count = record["vote_count"]

    return latency_ms, vote_count


def calculate_statistics(latencies):

    return {
        "p50_ms": float(
            np.percentile(latencies, 50)
        ),

        "p95_ms": float(
            np.percentile(latencies, 95)
        ),

        "mean_ms": float(
            np.mean(latencies)
        ),

        "min_ms": float(
            np.min(latencies)
        ),

        "max_ms": float(
            np.max(latencies)
        )
    }


def main():

    start_nodes = load_start_nodes()

    print(
        f"Loaded {len(start_nodes)} "
        f"benchmark start nodes."
    )

    # -----------------------------
    # Warm-up
    # -----------------------------

    with driver.session() as session:

        print("\nRunning warm-up...")

        for start_id in start_nodes[:WARMUP_ITERATIONS]:

            run_query(
                session,
                start_id
            )

        print("Warm-up completed.")

        # -----------------------------
        # Measured runs
        # -----------------------------

        measurements = []

        print("\nRunning measured aggregation queries...")

        for start_id in start_nodes:

            latency_ms, vote_count = run_query(
                session,
                start_id
            )

            measurements.append({
                "start_node": start_id,
                "latency_ms": latency_ms,
                "vote_count": vote_count
            })

    latencies = [
        measurement["latency_ms"]
        for measurement in measurements
    ]

    statistics = calculate_statistics(
        latencies
    )

    result = {
        "workload": "aggregation",
        "iterations": len(measurements),
        "p50_ms": statistics["p50_ms"],
        "p95_ms": statistics["p95_ms"],
        "mean_ms": statistics["mean_ms"],
        "min_ms": statistics["min_ms"],
        "max_ms": statistics["max_ms"],
        "measurements": measurements
    }

    output_file = "results/cognodb/cognodb_aggregation.json"

    with open(output_file, "w") as file:

        json.dump(
            result,
            file,
            indent=4
        )

    print("\n========== AGGREGATION RESULT ==========")

    print(
        f"Iterations: {result['iterations']}"
    )

    print(
        f"p50:        {result['p50_ms']:.4f} ms"
    )

    print(
        f"p95:        {result['p95_ms']:.4f} ms"
    )

    print(
        f"Mean:       {result['mean_ms']:.4f} ms"
    )

    print(
        f"Min:        {result['min_ms']:.4f} ms"
    )

    print(
        f"Max:        {result['max_ms']:.4f} ms"
    )

    print(
        f"\n✅ Results saved to {output_file}"
    )


if __name__ == "__main__":

    try:
        main()

    finally:
        driver.close()