import json
import statistics
import time

from databases.arcadedb.connection import driver, DATABASE


START_NODES_FILE = "data/benchmark/benchmark_start_nodes.json"
RESULT_FILE = "results/arcadedb/arcadedb_traversal.json"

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


def execute_traversal(session, node_id, hops):

    result = session.run(
        f"""
        MATCH (start:User {{nodeId: $node_id}})
        MATCH path = (start)-[*1..{hops}]->(target)
        RETURN count(target)
        """,
        node_id=node_id
    )

    list(result)


def run_benchmark(session, start_nodes, hops):

    print(f"\nRunning {hops}-hop benchmark...")
    print(
        f"Running {WARMUP_ITERATIONS} warm-up iterations..."
    )

    for i in range(WARMUP_ITERATIONS):

        node_id = start_nodes[
            i % len(start_nodes)
        ]

        execute_traversal(
            session,
            node_id,
            hops
        )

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

        execute_traversal(
            session,
            node_id,
            hops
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

    results = {}

    with driver.session(
        database=DATABASE
    ) as session:

        for hops in [1, 2, 3]:

            benchmark_result = run_benchmark(
                session,
                start_nodes,
                hops
            )

            results[
                f"{hops}_hop"
            ] = benchmark_result

            print(
                f"p50:  {benchmark_result['p50_ms']:.4f} ms"
            )
            print(
                f"p95:  {benchmark_result['p95_ms']:.4f} ms"
            )
            print(
                f"mean: {benchmark_result['mean_ms']:.4f} ms"
            )
            print(
                f"min:  {benchmark_result['min_ms']:.4f} ms"
            )
            print(
                f"max:  {benchmark_result['max_ms']:.4f} ms"
            )

    output = {
        "database": "arcadedb",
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

    driver.close()


if __name__ == "__main__":
    main()