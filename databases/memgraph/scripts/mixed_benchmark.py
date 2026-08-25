import json
import statistics
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import mgclient

from databases.memgraph.connection import (
    HOST,
    PORT,
    USERNAME,
    PASSWORD,
)


START_NODES_FILE = "data/benchmark/benchmark_start_nodes.json"
RESULT_FILE = "results/memgraph/memgraph_mixed.json"

TOTAL_OPERATIONS = 500
READ_OPERATIONS = 400
WRITE_OPERATIONS = 100

WORKERS = 5

WARMUP_ITERATIONS = 20


# --------------------------------------------------
# Load benchmark start nodes
# --------------------------------------------------

def load_start_nodes():

    with open(START_NODES_FILE) as file:
        return json.load(file)


# --------------------------------------------------
# Create connection
# --------------------------------------------------

def create_connection():

    conn = mgclient.connect(
        host=HOST,
        port=PORT,
        username=USERNAME,
        password=PASSWORD,
        sslmode=mgclient.MG_SSLMODE_REQUIRE
    )

    # Every operation is an implicit transaction.
    conn.autocommit = True

    return conn


# --------------------------------------------------
# Read operation
# --------------------------------------------------

def execute_read(
    cursor,
    node_id
):

    cursor.execute(
        """
        MATCH (u:User {nodeId: $node_id})
        RETURN u.nodeId
        """,
        {
            "node_id": node_id
        }
    )

    cursor.fetchall()


# --------------------------------------------------
# Write operation
# --------------------------------------------------

def execute_write(
    cursor,
    run_id,
    operation_id
):

    cursor.execute(
        """
        CREATE (b:BenchmarkWrite {
            run_id: $run_id,
            operation_id: $operation_id
        })
        """,
        {
            "run_id": run_id,
            "operation_id": operation_id
        }
    )

    cursor.fetchall()


# --------------------------------------------------
# Execute operations assigned to one worker
# --------------------------------------------------

def worker(
    operations,
    start_nodes,
    run_id
):

    conn = create_connection()
    cursor = conn.cursor()

    results = []

    try:

        for operation_id, operation_type in operations:

            node_id = start_nodes[
                operation_id % len(start_nodes)
            ]

            start = time.perf_counter()

            if operation_type == "read":

                execute_read(
                    cursor,
                    node_id
                )

            else:

                execute_write(
                    cursor,
                    run_id,
                    operation_id
                )

            end = time.perf_counter()

            latency_ms = (
                end - start
            ) * 1000

            results.append({
                "operation": operation_type,
                "operation_id": operation_id,
                "latency_ms": latency_ms
            })

    finally:

        cursor.close()
        conn.close()

    return results


# --------------------------------------------------
# Cleanup
# --------------------------------------------------

def cleanup_writes(run_id):

    conn = create_connection()
    cursor = conn.cursor()

    try:

        cursor.execute(
            """
            MATCH (b:BenchmarkWrite {
                run_id: $run_id
            })
            DELETE b
            """,
            {
                "run_id": run_id
            }
        )

        cursor.fetchall()

    finally:

        cursor.close()
        conn.close()


# --------------------------------------------------
# Percentile
# --------------------------------------------------

def percentile(
    values,
    percentile_value
):

    return statistics.quantiles(
        values,
        n=100,
        method="inclusive"
    )[percentile_value - 1]


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    start_nodes = load_start_nodes()

    print(
        f"Loaded {len(start_nodes)} benchmark start nodes."
    )

    print(
        f"Total operations: {TOTAL_OPERATIONS}"
    )

    print(
        f"Reads: {READ_OPERATIONS}"
    )

    print(
        f"Writes: {WRITE_OPERATIONS}"
    )

    print(
        f"Workers: {WORKERS}"
    )

    run_id = str(uuid.uuid4())

    print(
        f"Run ID: {run_id}"
    )

    # --------------------------------------------------
    # Warm-up
    # --------------------------------------------------

    print("\nRunning warm-up...")

    warmup_conn = create_connection()
    warmup_cursor = warmup_conn.cursor()

    try:

        for i in range(WARMUP_ITERATIONS):

            node_id = start_nodes[
                i % len(start_nodes)
            ]

            execute_read(
                warmup_cursor,
                node_id
            )

    finally:

        warmup_cursor.close()
        warmup_conn.close()

    print("Warm-up completed.")

    # --------------------------------------------------
    # Build workload
    # --------------------------------------------------

    operations = []

    for i in range(READ_OPERATIONS):

        operations.append(
            (
                i,
                "read"
            )
        )

    for i in range(WRITE_OPERATIONS):

        operations.append(
            (
                READ_OPERATIONS + i,
                "write"
            )
        )

    # --------------------------------------------------
    # Distribute operations evenly
    # --------------------------------------------------

    worker_operations = [
        []
        for _ in range(WORKERS)
    ]

    for index, operation in enumerate(operations):

        worker_operations[
            index % WORKERS
        ].append(operation)

    # --------------------------------------------------
    # Run workload
    # --------------------------------------------------

    print(
        "\nStarting mixed workload..."
    )

    start_time = time.perf_counter()

    all_results = []

    with ThreadPoolExecutor(
        max_workers=WORKERS
    ) as executor:

        futures = [
            executor.submit(
                worker,
                worker_ops,
                start_nodes,
                run_id
            )
            for worker_ops in worker_operations
        ]

        for future in futures:

            results = future.result()

            all_results.extend(
                results
            )

    end_time = time.perf_counter()

    elapsed = (
        end_time - start_time
    )

    # --------------------------------------------------
    # Validate operations
    # --------------------------------------------------

    if len(all_results) != TOTAL_OPERATIONS:

        raise RuntimeError(
            f"Expected {TOTAL_OPERATIONS} "
            f"operations but completed "
            f"{len(all_results)}"
        )

    # --------------------------------------------------
    # Separate latency values
    # --------------------------------------------------

    total_latencies = [
        result["latency_ms"]
        for result in all_results
    ]

    read_latencies = [
        result["latency_ms"]
        for result in all_results
        if result["operation"] == "read"
    ]

    write_latencies = [
        result["latency_ms"]
        for result in all_results
        if result["operation"] == "write"
    ]

    # --------------------------------------------------
    # Validate read/write counts
    # --------------------------------------------------

    if len(read_latencies) != READ_OPERATIONS:

        raise RuntimeError(
            f"Expected {READ_OPERATIONS} reads "
            f"but completed "
            f"{len(read_latencies)}"
        )

    if len(write_latencies) != WRITE_OPERATIONS:

        raise RuntimeError(
            f"Expected {WRITE_OPERATIONS} writes "
            f"but completed "
            f"{len(write_latencies)}"
        )

    # --------------------------------------------------
    # Statistics
    # --------------------------------------------------

    total_p50 = percentile(
        total_latencies,
        50
    )

    total_p95 = percentile(
        total_latencies,
        95
    )

    read_p50 = percentile(
        read_latencies,
        50
    )

    read_p95 = percentile(
        read_latencies,
        95
    )

    write_p50 = percentile(
        write_latencies,
        50
    )

    write_p95 = percentile(
        write_latencies,
        95
    )

    throughput = (
        TOTAL_OPERATIONS / elapsed
    )

    # --------------------------------------------------
    # Results
    # --------------------------------------------------

    print(
        "\n========== MIXED WORKLOAD =========="
    )

    print(
        f"Elapsed:    {elapsed:.4f} sec"
    )

    print(
        f"Throughput: {throughput:.2f} ops/sec"
    )

    print(
        f"Total p50:  {total_p50:.4f} ms"
    )

    print(
        f"Total p95:  {total_p95:.4f} ms"
    )

    print(
        f"Read p50:   {read_p50:.4f} ms"
    )

    print(
        f"Read p95:   {read_p95:.4f} ms"
    )

    print(
        f"Write p50:  {write_p50:.4f} ms"
    )

    print(
        f"Write p95:  {write_p95:.4f} ms"
    )

    # --------------------------------------------------
    # Cleanup
    # --------------------------------------------------

    print(
        "\nCleaning up benchmark writes..."
    )

    cleanup_writes(
        run_id
    )

    print(
        "Cleanup completed."
    )

    # --------------------------------------------------
    # Save result
    # --------------------------------------------------

    output = {

        "database": "memgraph",

        "workload": "mixed",

        "total_operations": TOTAL_OPERATIONS,

        "reads": READ_OPERATIONS,

        "writes": WRITE_OPERATIONS,

        "workers": WORKERS,

        "run_id": run_id,

        "elapsed_seconds": elapsed,

        "throughput_ops_per_second": throughput,

        "total_p50_ms": total_p50,

        "total_p95_ms": total_p95,

        "read_p50_ms": read_p50,

        "read_p95_ms": read_p95,

        "write_p50_ms": write_p50,

        "write_p95_ms": write_p95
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
        f"\n✅ Results saved to {RESULT_FILE}"
    )


if __name__ == "__main__":

    main()