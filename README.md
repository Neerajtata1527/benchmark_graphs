# Graph Database Cloud Benchmark

A reproducible benchmark comparing **CognoDB** with four other graph database platforms using the same graph dataset and a common workload suite.

> **Benchmark goal:** measure workload-specific behavior honestly rather than declare a universal winner. The benchmark focuses on ingestion, point/indexed lookup, 1/2/3-hop traversal, aggregation, and concurrent mixed read/write workloads.

---

## 1. Databases Tested

| Database | Deployment | Version / setup |
|---|---|---|
| **CognoDB** | Managed cloud | Free `c0` instance |
| **Neo4j** | Managed cloud | Neo4j Aura |
| **Memgraph** | Managed cloud | Memgraph Cloud |
| **ArcadeDB** | Local Docker | `arcadedata/arcadedb:26.8.1` |
| **ArangoDB** | Local Docker | `arangodb:latest` |

### Resource/fairness note

The assignment asks for equivalent vCPU, RAM, and storage across platforms. CognoDB's free tier is documented as **0.5 burstable vCPU, 256 MB RAM, and 1 GB disk**.

The managed platforms and local Docker deployments did not expose a directly comparable per-instance resource allocation in the benchmark environment. Therefore, this is **not a strict hardware-parity benchmark**. CognoDB/Neo4j/Memgraph were managed services, while ArcadeDB/ArangoDB were self-hosted locally. This limitation is explicitly reported rather than hidden.

The results should therefore be interpreted as **observed performance under the tested deployment configurations**, not as a universal ranking of database engines.

---

## 2. Dataset

### SNAP Wikipedia Vote Network (Wiki-Vote)

**Source:** Stanford Network Analysis Project (SNAP)  
https://snap.stanford.edu/data/wiki-Vote.html

The dataset is a directed social-network graph representing Wikipedia administrator voting relationships.

| Property | Value |
|---|---:|
| Nodes | **7,115** |
| Directed relationships | **103,689** |
| Relationship type | `VOTED_FOR` |
| Traversal direction | Outgoing |
| Benchmark start nodes | **100** |
| Start-node selection | Fixed set generated with **seed 42** |

The exact same dataset was loaded into every database.

The dataset comfortably satisfies the assignment's requirement for a public graph with at least 100,000 relationships.

---

## 3. Benchmark Workloads

The benchmark contains five workload categories.

### 3.1 Ingestion

Measures:

- Total wall-clock load time
- Nodes/second
- Relationships/second

The ingestion timer starts at the first database write and ends after the final node/relationship batch is committed. Local CSV parsing/preprocessing is performed outside the timed database-ingestion section.

### 3.2 Point Lookup

Looks up a known node using its identifier.

### 3.3 Indexed / Filtered Lookup

Performs the equivalent lookup using an indexed property.

Indexed property:

```text
User.nodeId
```

for Neo4j, CognoDB, and Memgraph.

ArcadeDB and ArangoDB use equivalent `nodeId` indexes in their respective schema/collection models.

### 3.4 Traversal

Measures:

- 1-hop traversal
- 2-hop traversal
- 3-hop traversal

The same fixed set of 100 start nodes is used across databases.

Traversal follows outgoing `VOTED_FOR` relationships.

### 3.5 Aggregation

A count/group-by style aggregation over the graph's user/relationship data.

### 3.6 Mixed Read/Write Workload

The mixed workload performs concurrent reads and writes.

The original configuration used:

```text
1,000 total operations
800 reads
200 writes
10 workers
80/20 read/write mix
```

For Memgraph, the workload was reduced because the original mixed workload was impractically slow. The reduced configuration was then used for Memgraph, ArcadeDB, and ArangoDB:

```text
500 total operations
400 reads
100 writes
5 workers
80/20 read/write mix
```

Because the configurations differ, mixed-workload throughput across all five databases must **not** be treated as a single apples-to-apples ranking.

---

## 4. Measurement Methodology

### Iterations

Read workloads were measured with 100 iterations where supported by the benchmark runner, following a warm-up phase.

The assignment recommends at least 100 measured iterations after warm-up and reporting percentiles rather than averages alone.

### Percentiles

The primary latency metrics are:

- **p50** — median latency
- **p95** — tail latency

Mean/min/max are retained in the raw JSON outputs where available, but p50/p95 are the primary comparison metrics.

### Client environment

All benchmark scripts were executed from the same benchmark project/client environment.

### Query execution

The benchmark keeps the logical workload equivalent across platforms while using each database's supported query interface.

- Neo4j: Cypher / Neo4j driver
- CognoDB: Cypher through the official Neo4j driver
- Memgraph: Cypher
- ArcadeDB: Cypher/Bolt interface
- ArangoDB: AQL

Query-language differences are therefore a methodology caveat, particularly for comparing execution-engine behavior across fundamentally different query languages.

---

# 5. Results

## 5.1 Ingestion

| Database | Time (s) | Nodes/s | Relationships/s |
|---|---:|---:|---:|
| Neo4j | 446.230 | 15.94 | 232.37 |
| CognoDB | 159.772 | 44.53 | 648.98 |
| Memgraph | 830.040 | 8.57 | 124.92 |
| ArcadeDB | 3033.089 | 2.35 | 34.19 |
| **ArangoDB** | **12.377** | **574.85** | **8377.45** |

### Observation

ArangoDB had the strongest ingestion result by a very large margin in this environment.

ArcadeDB had the slowest ingestion result, taking approximately **50.6 minutes** to load the same 7,115-node / 103,689-edge dataset.

---

## 5.2 Point and Indexed Lookup

All latency values are milliseconds.

| Database | Point p50 | Point p95 | Indexed p50 | Indexed p95 |
|---|---:|---:|---:|---:|
| Neo4j | 190.255 | 307.368 | 164.037 | 230.768 |
| CognoDB | 255.876 | 264.129 | 255.746 | 260.930 |
| Memgraph | 1844.990 | 2662.927 | 2149.633 | 2561.883 |
| **ArcadeDB** | **1.485** | **2.235** | **1.435** | **2.202** |
| ArangoDB | 48.150 | 52.666 | 48.021 | 48.894 |

### Indexed properties

| Database | Indexed property |
|---|---|
| Neo4j | `User.nodeId` |
| CognoDB | `User.nodeId` |
| Memgraph | `User.nodeId` |
| ArcadeDB | `User.nodeId` |
| ArangoDB | `nodeId` persistent index |

### Observation

ArcadeDB produced the lowest measured lookup latency in this benchmark, with an indexed p50 of approximately **1.43 ms**.

ArangoDB was the next fastest in the tested lookup workload at approximately **48 ms** p50.

---

## 5.3 Traversal Latency

All values are milliseconds.

### 1-hop

| Database | p50 | p95 |
|---|---:|---:|
| Neo4j | 144.450 | 306.863 |
| CognoDB | 264.679 | 268.601 |
| Memgraph | 1201.525 | 1265.758 |
| **ArcadeDB** | **3.331** | **7.794** |
| ArangoDB | 51.042 | 55.081 |

### 2-hop

| Database | p50 | p95 |
|---|---:|---:|
| Neo4j | 204.725 | 508.759 |
| CognoDB | 267.608 | 563.709 |
| Memgraph | 1228.362 | 1253.112 |
| **ArcadeDB** | **6.284** | **153.229** |
| ArangoDB | 50.824 | 71.466 |

### 3-hop

| Database | p50 | p95 |
|---|---:|---:|
| Neo4j | 352.604 | 823.490 |
| CognoDB | 562.414 | 1808.776 |
| Memgraph | 1228.962 | 1541.229 |
| **ArcadeDB** | **9.655** | **804.431** |
| ArangoDB | 231.541 | 3181.642 |

### Traversal observations

ArcadeDB produced the lowest p50 latency at all three traversal depths.

However, the p95 values show that deeper traversal can have significant tail latency:

- ArcadeDB 3-hop p95: **804.43 ms**
- ArangoDB 3-hop p95: **3181.64 ms**
- CognoDB 3-hop p95: **1808.78 ms**

This is why both median and tail latency are reported.

---

## 5.4 Aggregation

| Database | p50 (ms) | p95 (ms) |
|---|---:|---:|
| Neo4j | 199.201 | 206.558 |
| CognoDB | 267.324 | 270.315 |
| Memgraph | 1223.276 | 1327.653 |
| **ArcadeDB** | **1.178** | **1.495** |
| ArangoDB | 45.985 | 49.915 |

### Observation

ArcadeDB again produced the lowest measured aggregation latency.

ArangoDB was substantially faster than Neo4j, CognoDB, and Memgraph for this aggregation workload.

---

## 5.5 Mixed Read/Write Workload

### Original configuration

Neo4j and CognoDB:

```text
1,000 operations
800 reads
200 writes
10 workers
80% reads / 20% writes
```

| Database | Operations | Workers | Read/Write | Throughput |
|---|---:|---:|---:|---:|
| Neo4j | 1,000 | 10 | 800 / 200 | 52.77 ops/s |
| CognoDB | 1,000 | 10 | 800 / 200 | 37.51 ops/s |

### Reduced configuration

Memgraph, ArcadeDB and ArangoDB:

```text
500 operations
400 reads
100 writes
5 workers
80% reads / 20% writes
```

| Database | Operations | Workers | Read/Write | Throughput |
|---|---:|---:|---:|---:|
| Memgraph | 500 | 5 | 400 / 100 | 0.83 ops/s |
| **ArcadeDB** | 500 | 5 | 400 / 100 | **138.29 ops/s** |
| ArangoDB | 500 | 5 | 400 / 100 | 110.15 ops/s |

### Reduced-workload latency

| Database | Total p50 | Total p95 | Read p50 | Read p95 | Write p50 | Write p95 |
|---|---:|---:|---:|---:|---:|---:|
| ArcadeDB | 3.747 | 155.080 | 3.379 | 6.395 | 95.858 | 661.090 |
| ArangoDB | 44.070 | 50.512 | 43.987 | 44.767 | 47.566 | 57.832 |
| Memgraph | — | — | — | — | — | — |

Memgraph completed the reduced mixed workload in approximately **604 seconds**, yielding **0.83 ops/s**. The runner did not emit the same detailed latency breakdown as the other databases.

### Mixed-workload caveat

The mixed workload is **not directly comparable across all five databases** because two different operation/concurrency configurations were used.

The purpose of retaining the result is to document observed concurrent read/write behavior, not to create an unfair universal ranking.

---

# 6. Verification

The benchmark dataset was verified after ingestion for the databases where the verification runner was available.

### Expected

```text
Nodes:          7,115
Relationships:  103,689
```

### Verified

| Database | Nodes | Relationships | Verification |
|---|---:|---:|---|
| Neo4j | 7,115 | 103,689 | Passed |
| CognoDB | 7,115 | 103,689 | Ingestion completed |
| Memgraph | 7,115 | 103,689 | Passed |
| ArcadeDB | 7,115 | 103,689 | Passed |
| ArangoDB | 7,115 | 103,689 | Passed |

The final ArcadeDB and ArangoDB verification runs explicitly confirmed both node and relationship counts.

---

# 7. What the Results Show

The benchmark does **not** identify one universally best database. Instead, the results show clear workload-dependent trade-offs.

### ArangoDB: ingestion strength

ArangoDB was by far the fastest platform for ingestion in this test:

- **574.85 nodes/s**
- **8,377.45 relationships/s**
- **12.38 seconds total**

It also delivered moderate lookup and aggregation latency and strong reduced mixed-workload throughput.

### ArcadeDB: query-latency strength

ArcadeDB showed the lowest measured query latency across the completed lookup, traversal and aggregation workloads:

- Indexed lookup p50: **1.435 ms**
- 1-hop traversal p50: **3.332 ms**
- 2-hop traversal p50: **6.284 ms**
- 3-hop traversal p50: **9.655 ms**
- Aggregation p50: **1.178 ms**

However, the same platform took **3033.09 seconds** to ingest the dataset.

This creates a strong observed trade-off between ingestion performance and query latency in this environment.

### Neo4j: graph-database baseline

Neo4j provides a useful mature graph-database baseline. Its lookup and traversal results were generally faster than CognoDB and Memgraph in this test, while remaining considerably slower than ArcadeDB.

### CognoDB: target platform baseline

CognoDB was evaluated using its free `c0` instance and the official Neo4j driver over its Bolt endpoint.

Its performance was relatively consistent across the tested workloads, although its query latency was higher than ArcadeDB and ArangoDB in most measurements.

### Memgraph: concurrency and latency limitation

Memgraph showed substantially higher latency in the tested workloads.

For example:

- Indexed lookup p50: **2149.63 ms**
- 1-hop traversal p50: **1201.52 ms**
- Aggregation p50: **1223.28 ms**

Its mixed workload required a reduced configuration and still took approximately **604 seconds** for only 500 operations.

This is an observed benchmark result under the tested configuration, not a general claim about Memgraph performance.

---

# 8. Methodology Caveats and Limitations

This section is intentionally explicit because benchmark results are only meaningful when their limitations are visible.

### 8.1 Resource parity

The assignment specifies equivalent vCPU, RAM and storage across platforms.

The actual environment did not provide strict per-instance resource parity:

- CognoDB, Neo4j and Memgraph were managed services.
- ArcadeDB and ArangoDB were run locally in Docker.
- The managed platforms did not expose directly comparable resource allocation information in the benchmark environment.
- The local Docker databases were not independently capped to exactly match CognoDB's `0.5 vCPU / 256 MB / 1 GB` allocation.

Therefore, the results should **not** be interpreted as a controlled hardware-normalized benchmark.

### 8.2 Managed vs self-hosted deployment

ArcadeDB and ArangoDB were self-hosted locally, while CognoDB, Neo4j and Memgraph used managed services.

This introduces differences in:

- network path
- storage implementation
- CPU scheduling
- memory availability
- service-side throttling
- infrastructure overhead

This is an important limitation when interpreting absolute latency numbers.

### 8.3 Query-language differences

Neo4j, CognoDB, Memgraph and ArcadeDB were exercised through Cypher-compatible interfaces.

ArangoDB used AQL.

The benchmark attempts to keep the **logical operation** equivalent, but query optimizers and execution engines are necessarily different.

### 8.4 Mixed workload configuration

The original mixed workload was:

```text
1,000 operations / 10 workers / 80% reads / 20% writes
```

Memgraph could not complete that workload within a practical runtime, so the configuration was reduced to:

```text
500 operations / 5 workers / 80% reads / 20% writes
```

The reduced configuration was then used for Memgraph, ArcadeDB and ArangoDB.

Therefore, mixed-workload throughput should be compared primarily **within the same configuration group**.

### 8.5 ArangoDB traversal iteration count

The initial ArangoDB traversal run encountered a request timeout during the 3-hop workload.

The traversal benchmark was subsequently run with:

```text
10 warm-up iterations
50 measured iterations
```

The final 1/2/3-hop values reported above are from that successful run.

### 8.6 Tail latency

Some workloads show a large difference between p50 and p95, particularly at deeper traversal depths.

For example, ArangoDB's 3-hop traversal was:

```text
p50: 231.54 ms
p95: 3181.64 ms
```

Reporting only averages or medians would hide this behavior, which is why both p50 and p95 are included.

### 8.7 Free-tier / infrastructure effects

Managed free tiers may introduce:

- network latency
- CPU throttling
- shared-resource effects
- cold/warm behavior
- service-side limits

These effects are part of the observed environment and should not be generalized to paid production configurations.

---

# 9. Reproducibility

The repository is organized so that database-specific connection code and benchmark runners are separated by platform.

```text
benchmark/
├── databases/
│   ├── neo4j/
│   ├── cognodb/
│   ├── memgraph/
│   ├── arcadedb/
│   └── arangodb/
│
├── data/
│
├── results/
│   ├── neo4j/
│   ├── cognodb/
│   ├── memgraph/
│   ├── arcadedb/
│   ├── arangodb/
│   ├── benchmark_summary.json
│   └── final_benchmark_comparison.csv
│
├── README.md
├── pyproject.toml
└── ...
```

The raw JSON files contain the individual benchmark outputs.

`benchmark_summary.json` is the normalized machine-readable summary.

`final_benchmark_comparison.csv` is the review-friendly tabular summary.

---

# 10. Setup

## Requirements

- Python 3.x
- `uv`
- Docker Desktop for the self-hosted databases
- Free/entry-level database accounts where applicable
- Network access to the managed database instances

Install dependencies with:

```powershell
uv sync
```

## Environment variables

Credentials and connection details are stored in `.env` and are **not committed to Git**.

Example structure:

```env
NEO4J_URI=...
NEO4J_USERNAME=...
NEO4J_PASSWORD=...

COGNODB_URI=...
COGNODB_USERNAME=...
COGNODB_PASSWORD=...

MEMGRAPH_URI=...
MEMGRAPH_USERNAME=...
MEMGRAPH_PASSWORD=...

ARCADEDB_URI=...
ARCADEDB_USERNAME=...
ARCADEDB_PASSWORD=...

ARANGODB_URI=...
ARANGODB_USERNAME=...
ARANGODB_PASSWORD=...
```

Use the variable names expected by each database's `connection.py`. Never place real passwords, private connection URIs, or credentials in source files.

---

# 11. Running the Benchmarks

Each platform has its own database directory and scripts.

A typical workflow is:

```powershell
# 1. Test connectivity
uv run python -m databases.<database>.scripts.test_<database>_connection

# 2. Load the dataset
uv run python -m databases.<database>.scripts.<database>_ingestion

# 3. Configure/verify indexes where applicable
uv run python -m databases.<database>.scripts.setup_<database>

# 4. Run lookup benchmark
uv run python -m databases.<database>.scripts.lookup_benchmark

# 5. Run traversal benchmark
uv run python -m databases.<database>.scripts.traversal_benchmark

# 6. Run aggregation benchmark
uv run python -m databases.<database>.scripts.aggregation_benchmark

# 7. Run mixed workload
uv run python -m databases.<database>.scripts.mixed_benchmark

# 8. Verify final dataset
uv run python -m databases.<database>.scripts.verify_<database>
```

Exact script names are available inside each database directory.

---

# 12. Results Artifacts

The `results/` directory contains both raw and normalized benchmark outputs.

```text
results/
├── neo4j/
│   ├── neo4j_ingestion.json
│   ├── neo4j_lookup.json
│   ├── neo4j_traversal.json
│   ├── neo4j_aggregation.json
│   └── neo4j_mixed.json
│
├── cognodb/
│   ├── cognodb_ingestion.json
│   ├── cognodb_lookup.json
│   ├── cognodb_traversal.json
│   ├── cognodb_aggregation.json
│   └── cognodb_mixed.json
│
├── memgraph/
│   ├── memgraph_ingestion.json
│   ├── memgraph_lookup.json
│   ├── memgraph_traversal.json
│   ├── memgraph_aggregation.json
│   └── memgraph_mixed.json
│
├── arcadedb/
│   ├── arcadedb_ingestion.json
│   ├── arcadedb_lookup.json
│   ├── arcadedb_traversal.json
│   ├── arcadedb_aggregation.json
│   └── arcadedb_mixed.json
│
├── arangodb/
│   ├── arangodb_ingestion.json
│   ├── arangodb_lookup.json
│   ├── arangodb_traversal.json
│   ├── arangodb_aggregation.json
│   └── arangodb_mixed.json
│
├── benchmark_summary.json
└── final_benchmark_comparison.csv
```

---

# 13. Final Takeaway

The benchmark demonstrates that graph-database performance is highly workload-dependent.

**ArangoDB** was the strongest ingestion performer in this environment, completing ingestion in **12.38 seconds** and sustaining **8,377.45 relationships/s**.

**ArcadeDB** produced the lowest measured query latency across lookup, traversal and aggregation workloads, but required **3033.09 seconds** for ingestion.

**Neo4j** provided a useful mature graph-database baseline, while **CognoDB** served as the primary managed-cloud target platform.

**Memgraph** showed substantially higher latency under the tested configuration and required a reduced mixed workload because of runtime constraints.

The most important conclusion is therefore not that one database universally wins, but that **the appropriate database depends heavily on workload characteristics and deployment constraints**.

These results are specific to the tested dataset, client environment, deployment tiers, network conditions and benchmark configurations. They should be treated as a reproducible engineering experiment rather than a universal database ranking.

---

## License / Assignment

Prepared as part of the **Wexa AI — CognoDB Graph Database Cloud Benchmarking Take-Home Assignment**.
