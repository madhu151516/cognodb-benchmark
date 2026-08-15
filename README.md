# CognoDB Cloud vs Neo4j Benchmark

A reproducible benchmark comparing **CognoDB Cloud** and **Neo4j** using the GitHub MUSAE social-network dataset.

The benchmark evaluates graph query latency and concurrent mixed read/write performance using the same dataset and equivalent workloads.

---

## Objective

The objective of this project is to evaluate the performance characteristics of CognoDB Cloud and Neo4j using:

- Graph traversal queries
- Point lookups
- Filtered lookups
- Aggregation queries
- Concurrent mixed read/write workloads
- p50 latency
- p95 latency
- Throughput
- Successful and failed operations

The benchmark follows the methodology specified in the Wexa AI take-home assignment:

- Same dataset
- Reproducible workloads
- Warm-up iterations before measurement
- 100 measurement iterations for read workloads
- p50 and p95 latency reporting
- Concurrent mixed read/write workload
- Honest reporting of failures and limitations

---

# Dataset

## GitHub MUSAE

Dataset: **GitHub MUSAE social network**

The dataset contains GitHub users and their social relationships.

Dataset characteristics used in this benchmark:

| Metric | Value |
|---|---:|
| Nodes | 37,700 |
| Relationships | 289,003 |

Dataset file:

```text
data/raw/musae_git_edges.csv