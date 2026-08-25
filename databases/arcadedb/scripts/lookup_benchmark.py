import json
import statistics
import time

from databases.arcadedb.connection import driver, DATABASE


START_NODES_FILE = "data/benchmark/benchmark_start_nodes.json"
RESULT_FILE = "results/arcadedb/arcadedb_lookup.json"

ITERATIONS = 100
WARMUP_ITERATIONS = 20


def load_start_nodes():
    with open(START_NODES_FILE) as file:
        return json.load(file)


def percentile(values, p):
    return statistics.quantiles(
        values,
        n=100,
        method="inclusive"
    )[p - 1]


def point_lookup(session, node_id):

    result = session.run(
        """
        MATCH (u:User)
        WHERE u.nodeId = $node_id
        RETURN u.nodeId
        """,
        node_id=node_id
    )

    list(result)


def indexed_lookup(session, node_id):

    result = session.run(
        """
        MATCH (u:User)
        WHERE u.nodeId = $node_id
        RETURN u.nodeId
        """,
        node_id=node_id
    )

    list(result)


def run_benchmark(session, start_nodes, lookup_function):

    print("Running 20 warm-up iterations...")

    for i in range(WARMUP_ITERATIONS):

        node_id = start_nodes[
            i % len(start_nodes)
        ]

        lookup_function(
            session,
            node_id
        )

    print("Warm-up completed.")

    print(
        "Running 100 measured iterations..."
    )

    latencies = []

    for i in range(ITERATIONS):

        node_id = start_nodes[
            i % len(start_nodes)
        ]

        start = time.perf_counter()

        lookup_function(
            session,
            node_id
        )

        end = time.perf_counter()

        latencies.append(
            (end - start) * 1000
        )

    return {
        "p50_ms": percentile(latencies, 50),
        "p95_ms": percentile(latencies, 95),
        "mean_ms": statistics.mean(latencies),
        "min_ms": min(latencies),
        "max_ms": max(latencies)
    }


def main():

    start_nodes = load_start_nodes()

    print(
        f"Loaded {len(start_nodes)} "
        "benchmark start nodes."
    )

    with driver.session(
        database=DATABASE
    ) as session:

        print("\n========== POINT_LOOKUP ==========")

        point_results = run_benchmark(
            session,
            start_nodes,
            point_lookup
        )

        print(
            f"p50:  {point_results['p50_ms']:.4f} ms"
        )
        print(
            f"p95:  {point_results['p95_ms']:.4f} ms"
        )
        print(
            f"mean: {point_results['mean_ms']:.4f} ms"
        )
        print(
            f"min:  {point_results['min_ms']:.4f} ms"
        )
        print(
            f"max:  {point_results['max_ms']:.4f} ms"
        )

        print("\n========== INDEXED_LOOKUP ==========")

        indexed_results = run_benchmark(
            session,
            start_nodes,
            indexed_lookup
        )

        print(
            f"p50:  {indexed_results['p50_ms']:.4f} ms"
        )
        print(
            f"p95:  {indexed_results['p95_ms']:.4f} ms"
        )
        print(
            f"mean: {indexed_results['mean_ms']:.4f} ms"
        )
        print(
            f"min:  {indexed_results['min_ms']:.4f} ms"
        )
        print(
            f"max:  {indexed_results['max_ms']:.4f} ms"
        )

    output = {
        "database": "arcadedb",
        "workload": "lookup",
        "iterations": ITERATIONS,
        "warmup_iterations": WARMUP_ITERATIONS,
        "point_lookup": point_results,
        "indexed_lookup": indexed_results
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

    driver.close()


if __name__ == "__main__":
    main()