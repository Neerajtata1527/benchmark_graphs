import json
import random
import time
import uuid

import numpy as np

from concurrent.futures import ThreadPoolExecutor, as_completed

from databases.cognodb.connection import driver


START_NODES_FILE = "data/benchmark/benchmark_start_nodes.json"

TOTAL_OPERATIONS = 1000
READ_RATIO = 0.80
WRITE_RATIO = 0.20

WORKERS = 10

RANDOM_SEED = 42


READ_QUERY = """
    MATCH (u:User {nodeId: $node_id})
    RETURN u.nodeId
"""


WRITE_QUERY = """
    MATCH (u:User {nodeId: $source_id})
    MATCH (v:User {nodeId: $target_id})
    CREATE (u)-[:BENCHMARK_WRITE {
        run_id: $run_id,
        op_id: $op_id
    }]->(v)
    RETURN u.nodeId
"""


CLEANUP_QUERY = """
    MATCH ()-[r:BENCHMARK_WRITE {run_id: $run_id}]->()
    DELETE r
"""


def load_start_nodes():

    with open(START_NODES_FILE) as file:
        return json.load(file)


def create_operations(start_nodes):

    random.seed(RANDOM_SEED)

    read_count = int(
        TOTAL_OPERATIONS * READ_RATIO
    )

    write_count = (
        TOTAL_OPERATIONS - read_count
    )

    operations = []

    # -----------------------------
    # READ operations
    # -----------------------------

    for i in range(read_count):

        node_id = random.choice(
            start_nodes
        )

        operations.append({
            "type": "read",
            "op_id": i,
            "node_id": node_id
        })

    # -----------------------------
    # WRITE operations
    # -----------------------------

    for i in range(write_count):

        source_index = i % len(start_nodes)

        target_index = (
            (i + 1) % len(start_nodes)
        )

        operations.append({
            "type": "write",
            "op_id": read_count + i,
            "source_id": start_nodes[source_index],
            "target_id": start_nodes[target_index]
        })

    # Shuffle operation order
    random.shuffle(operations)

    return operations


def execute_operation(
    operation,
    run_id
):

    with driver.session() as session:

        start = time.perf_counter()

        if operation["type"] == "read":

            result = session.run(
                READ_QUERY,
                node_id=operation["node_id"]
            )

            result.consume()

        else:

            result = session.run(
                WRITE_QUERY,
                source_id=operation["source_id"],
                target_id=operation["target_id"],
                run_id=run_id,
                op_id=operation["op_id"]
            )

            result.consume()

        end = time.perf_counter()

    return {
        "op_id": operation["op_id"],
        "type": operation["type"],
        "latency_ms": (
            end - start
        ) * 1000
    }


def cleanup(run_id):

    print("\nCleaning up benchmark writes...")

    with driver.session() as session:

        session.run(
            CLEANUP_QUERY,
            run_id=run_id
        ).consume()

    print("Cleanup completed.")


def calculate_percentiles(latencies):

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

    operations = create_operations(
        start_nodes
    )

    run_id = str(
        uuid.uuid4()
    )

    print(
        f"Total operations: {len(operations)}"
    )

    print(
        f"Reads: {sum(
            op['type'] == 'read'
            for op in operations
        )}"
    )

    print(
        f"Writes: {sum(
            op['type'] == 'write'
            for op in operations
        )}"
    )

    print(
        f"Workers: {WORKERS}"
    )

    print(
        f"Run ID: {run_id}"
    )

    # -----------------------------
    # Warm-up
    # -----------------------------

    print("\nRunning warm-up...")

    with driver.session() as session:

        for node_id in start_nodes[:20]:

            session.run(
                READ_QUERY,
                node_id=node_id
            ).consume()

    print("Warm-up completed.")

    # -----------------------------
    # Measured workload
    # -----------------------------

    print("\nStarting mixed workload...")

    results = []

    workload_start = time.perf_counter()

    with ThreadPoolExecutor(
        max_workers=WORKERS
    ) as executor:

        futures = [
            executor.submit(
                execute_operation,
                operation,
                run_id
            )
            for operation in operations
        ]

        for future in as_completed(futures):

            results.append(
                future.result()
            )

    workload_end = time.perf_counter()

    elapsed_seconds = (
        workload_end - workload_start
    )

    # -----------------------------
    # Statistics
    # -----------------------------

    total_latencies = [
        result["latency_ms"]
        for result in results
    ]

    read_latencies = [
        result["latency_ms"]
        for result in results
        if result["type"] == "read"
    ]

    write_latencies = [
        result["latency_ms"]
        for result in results
        if result["type"] == "write"
    ]

    total_stats = calculate_percentiles(
        total_latencies
    )

    read_stats = calculate_percentiles(
        read_latencies
    )

    write_stats = calculate_percentiles(
        write_latencies
    )

    throughput = (
        TOTAL_OPERATIONS /
        elapsed_seconds
    )

    output = {
        "workload": "mixed_read_write",

        "total_operations":
            TOTAL_OPERATIONS,

        "read_operations":
            len(read_latencies),

        "write_operations":
            len(write_latencies),

        "read_ratio":
            READ_RATIO,

        "write_ratio":
            WRITE_RATIO,

        "workers":
            WORKERS,

        "elapsed_seconds":
            elapsed_seconds,

        "throughput_ops_per_sec":
            throughput,

        "total": total_stats,

        "read": read_stats,

        "write": write_stats,

        "operations":
            results
    }

    # -----------------------------
    # Cleanup
    # -----------------------------

    cleanup(run_id)

    # -----------------------------
    # Save results
    # -----------------------------

    output_file = (
        "results/cognodb/cognodb_mixed.json"
    )

    with open(output_file, "w") as file:

        json.dump(
            output,
            file,
            indent=4
        )

    print(
        "\n========== MIXED WORKLOAD =========="
    )

    print(
        f"Elapsed:    "
        f"{elapsed_seconds:.4f} sec"
    )

    print(
        f"Throughput: "
        f"{throughput:.2f} ops/sec"
    )

    print(
        f"Total p50:  "
        f"{total_stats['p50_ms']:.4f} ms"
    )

    print(
        f"Total p95:  "
        f"{total_stats['p95_ms']:.4f} ms"
    )

    print(
        f"Read p50:   "
        f"{read_stats['p50_ms']:.4f} ms"
    )

    print(
        f"Read p95:   "
        f"{read_stats['p95_ms']:.4f} ms"
    )

    print(
        f"Write p50:  "
        f"{write_stats['p50_ms']:.4f} ms"
    )

    print(
        f"Write p95:  "
        f"{write_stats['p95_ms']:.4f} ms"
    )

    print(
        f"\n✅ Results saved to {output_file}"
    )


if __name__ == "__main__":

    try:
        main()

    finally:
        driver.close()