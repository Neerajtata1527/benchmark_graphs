import json
import time

import numpy as np

from databases.cognodb.connection import driver


START_NODES_FILE = "data/benchmark/benchmark_start_nodes.json"

WARMUP_ITERATIONS = 20

TRAVERSAL_QUERIES = {
    1: """
        MATCH (u:User {nodeId: $start_id})
              -[:VOTED_FOR]->
              (v)
        RETURN DISTINCT v.nodeId
    """,

    2: """
        MATCH (u:User {nodeId: $start_id})
              -[:VOTED_FOR]->
              ()
              -[:VOTED_FOR]->
              (v)
        RETURN DISTINCT v.nodeId
    """,

    3: """
        MATCH (u:User {nodeId: $start_id})
              -[:VOTED_FOR]->
              ()
              -[:VOTED_FOR]->
              ()
              -[:VOTED_FOR]->
              (v)
        RETURN DISTINCT v.nodeId
    """
}

def load_start_nodes(): #/
    with open(START_NODES_FILE) as file:
        return json.load(file)


def run_query(session, query, start_id):
    start = time.perf_counter()

    result = session.run(
        query,
        start_id=start_id
    )

    records = list(result)

    end = time.perf_counter()

    latency_ms = (end - start) * 1000 #/

    return latency_ms, len(records) #/


def calculate_percentiles(latencies):
    return {
        "p50_ms": float(np.percentile(latencies, 50)), #/
        "p95_ms": float(np.percentile(latencies, 95)), #/
        "mean_ms": float(np.mean(latencies)), #/
        "min_ms": float(np.min(latencies)), #/
        "max_ms": float(np.max(latencies)) #/
    }


def benchmark_hop(session, hop, start_nodes):

    query = TRAVERSAL_QUERIES[hop]

    # -----------------------------
    # Warm-up
    # -----------------------------

    for start_id in start_nodes[:WARMUP_ITERATIONS]:

        run_query(
            session,
            query,
            start_id
        )

    # -----------------------------
    # Measured runs
    # -----------------------------

    measurements = []

    for start_id in start_nodes:

        latency_ms, result_count = run_query(
            session,
            query,
            start_id
        )

        measurements.append({
            "start_node": start_id,
            "latency_ms": latency_ms,
            "result_count": result_count
        })

    latencies = [
        measurement["latency_ms"]
        for measurement in measurements
    ]

    statistics = calculate_percentiles(latencies)

    return {
        "hop": hop,
        "iterations": len(measurements),
        "p50_ms": statistics["p50_ms"],
        "p95_ms": statistics["p95_ms"],
        "mean_ms": statistics["mean_ms"],
        "min_ms": statistics["min_ms"],
        "max_ms": statistics["max_ms"],
        "measurements": measurements
    }


def main():

    start_nodes = load_start_nodes() #/

    print(
        f"Loaded {len(start_nodes)} "
        f"benchmark start nodes."
    )

    results = []

    with driver.session() as session:

        for hop in [1, 2, 3]:

            print(
                f"\nRunning {hop}-hop benchmark..."
            )

            result = benchmark_hop(
                session,
                hop,
                start_nodes
            )

            results.append(result)

            print(
                f"p50:  {result['p50_ms']:.4f} ms"
            )

            print(
                f"p95:  {result['p95_ms']:.4f} ms"
            )

            print(
                f"mean: {result['mean_ms']:.4f} ms"
            )

            print(
                f"min:  {result['min_ms']:.4f} ms"
            )

            print(
                f"max:  {result['max_ms']:.4f} ms"
            )

    output_file = "results/cognodb/cognodb_traversal.json"

    with open(output_file, "w") as file:

        json.dump(
            results,
            file,
            indent=4
        )

    print(
        f"\n✅ Results saved to {output_file}"
    )


if __name__ == "__main__":

    try:
        main()

    finally:
        driver.close()