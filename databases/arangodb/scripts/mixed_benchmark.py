import json
import statistics
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed

from databases.arangodb.connection import db


RESULT_FILE = "results/arangodb/arangodb_mixed.json"

TOTAL_OPERATIONS = 500
READ_OPERATIONS = 400
WRITE_OPERATIONS = 100
WORKERS = 5

WARMUP_OPERATIONS = 50

START_NODES_FILE = "data/benchmark/benchmark_start_nodes.json"

VERTEX_COLLECTION = "users"
EDGE_COLLECTION = "voted_for"


def load_start_nodes():

    with open(START_NODES_FILE) as file:
        return json.load(file)


def percentile(values, p):

    return statistics.quantiles(
        values,
        n=100,
        method="inclusive"
    )[p - 1]


def execute_read(db_handle, node_id):

    cursor = db_handle.aql.execute(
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


def execute_write(
    db_handle,
    node_id,
    run_id,
    operation_id
):

    write_id = f"{run_id}_{operation_id}"

    cursor = db_handle.aql.execute(
        """
        INSERT {
            _from: @from_vertex,
            _to: @to_vertex,
            runId: @run_id,
            operationId: @operation_id,
            writeId: @write_id
        }
        INTO voted_for
        RETURN NEW
        """,
        bind_vars={
            "from_vertex": f"users/{node_id}",
            "to_vertex": f"users/{node_id}",
            "run_id": run_id,
            "operation_id": operation_id,
            "write_id": write_id
        }
    )

    list(cursor)


def cleanup_writes(db_handle, run_id):

    cursor = db_handle.aql.execute(
        """
        FOR edge IN voted_for
            FILTER edge.runId == @run_id
            REMOVE edge IN voted_for
        """,
        bind_vars={
            "run_id": run_id
        }
    )

    list(cursor)


def worker(
    worker_id,
    operations,
    start_nodes,
    run_id
):

    local_results = []

    for operation in operations:

        node_id = start_nodes[
            operation["index"] % len(start_nodes)
        ]

        start = time.perf_counter()

        if operation["type"] == "read":

            execute_read(
                db,
                node_id
            )

        else:

            execute_write(
                db,
                node_id,
                run_id,
                operation["id"]
            )

        end = time.perf_counter()

        local_results.append({
            "type": operation["type"],
            "latency_ms": (
                end - start
            ) * 1000
        })

    return local_results


def create_operations():

    operations = []

    for i in range(READ_OPERATIONS):

        operations.append({
            "id": i,
            "index": i,
            "type": "read"
        })

    for i in range(WRITE_OPERATIONS):

        operations.append({
            "id": READ_OPERATIONS + i,
            "index": i,
            "type": "write"
        })

    return operations


def main():

    start_nodes = load_start_nodes()

    print(
        f"Loaded {len(start_nodes)} "
        "benchmark start nodes."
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

    for i in range(WARMUP_OPERATIONS):

        node_id = start_nodes[
            i % len(start_nodes)
        ]

        execute_read(
            db,
            node_id
        )

    print("Warm-up completed.")

    # --------------------------------------------------
    # Mixed workload
    # --------------------------------------------------

    operations = create_operations()

    chunks = [
        operations[i::WORKERS]
        for i in range(WORKERS)
    ]

    print("\nStarting mixed workload...")

    start_time = time.perf_counter()

    all_results = []

    try:

        with ThreadPoolExecutor(
            max_workers=WORKERS
        ) as executor:

            futures = []

            for worker_id, chunk in enumerate(chunks):

                futures.append(
                    executor.submit(
                        worker,
                        worker_id,
                        chunk,
                        start_nodes,
                        run_id
                    )
                )

            for future in as_completed(futures):

                all_results.extend(
                    future.result()
                )

    except Exception:

        print(
            "\n❌ Mixed workload failed."
        )

        print(
            "Benchmark results were not saved."
        )

        raise

    elapsed = (
        time.perf_counter()
        - start_time
    )

    # --------------------------------------------------
    # Statistics
    # --------------------------------------------------

    total_latencies = [
        result["latency_ms"]
        for result in all_results
    ]

    read_latencies = [
        result["latency_ms"]
        for result in all_results
        if result["type"] == "read"
    ]

    write_latencies = [
        result["latency_ms"]
        for result in all_results
        if result["type"] == "write"
    ]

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
        db,
        run_id
    )

    print(
        "Cleanup completed."
    )

    # --------------------------------------------------
    # Save results
    # --------------------------------------------------

    output = {

        "database": "arangodb",

        "workload": "mixed",

        "total_operations": TOTAL_OPERATIONS,

        "read_operations": READ_OPERATIONS,

        "write_operations": WRITE_OPERATIONS,

        "workers": WORKERS,

        "run_id": run_id,

        "elapsed_seconds": elapsed,

        "throughput_ops_per_sec": throughput,

        "total": {
            "p50_ms": total_p50,
            "p95_ms": total_p95
        },

        "read": {
            "p50_ms": read_p50,
            "p95_ms": read_p95
        },

        "write": {
            "p50_ms": write_p50,
            "p95_ms": write_p95
        }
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