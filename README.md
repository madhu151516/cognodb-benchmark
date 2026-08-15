# CognoDB Cloud Benchmark



A reproducible benchmark of CognoDB Cloud using the GitHub MUSAE social-network dataset.



## Objective



This project benchmarks CognoDB Cloud using graph traversal, lookup, aggregation, and concurrent mixed read/write workloads.



The benchmark follows the methodology specified in the Wexa AI take-home assignment:



\- Same dataset

\- Reproducible workloads

\- Warm-up iterations before measurement

\- 100 measurement iterations for read workloads

\- p50 and p95 latency reporting

\- Concurrent mixed read/write workload

\- Honest reporting of failures and limitations



## Dataset



Dataset: GitHub MUSAE



Source: UCI Machine Learning Repository / GitHub social network dataset



Dataset used:



\- Nodes: 37,700

\- Relationships: 289,003

\- CSV file: `data/raw/musae\_git\_edges.csv`



Dataset validation:



\- Duplicate rows: 0

\- Self-loops: 0



The dataset contains more than the required 100,000 relationships.



## Environment



Operating system:



\- Windows

\- Python 3.13

\- neo4j Python driver 6.2.0

\- pandas 3.0.5

\- python-dotenv 1.2.2



The benchmark client runs from a local Windows machine.



## CognoDB Configuration



Database:



\- CognoDB Cloud

\- Protocol: Bolt over TLS

\- Driver: Official Neo4j Python driver

\- Username: `cognodb`



Credentials are stored locally in `.env` and are not committed to this repository.



## Data Loading



The dataset was loaded into CognoDB using the official Neo4j Python driver.



\- Nodes loaded: 37,700

\- Relationships loaded: 289,003



### Node loading



\- Node load time: 36.270 seconds

\- Node throughput: 1,039.41 nodes/second



### Relationship loading



\- Relationship load time: 222.846 seconds

\- Relationship throughput: 1,296.87 relationships/second



### Total loading time



\- 259.117 seconds



The database was verified after loading:



\- Database nodes: 37,700

\- Database relationships: 289,003



## Query Benchmark Methodology



Read workloads use:



\- 20 warm-up iterations

\- 100 measurement iterations

\- Randomly selected start nodes

\- Fixed random seed: 42

\- p50 latency

\- p95 latency

\- Minimum latency

\- Maximum latency

\- Mean latency



## CognoDB Query Results



### Point Lookup



\- Successful iterations: 100/100

\- p50: 311.025 ms

\- p95: 542.186 ms

\- Mean: 350.309 ms

\- Minimum: 271.881 ms

\- Maximum: 733.167 ms



### Filtered Lookup



\- Successful iterations: 100/100

\- p50: 394.827 ms

\- p95: 698.866 ms

\- Mean: 423.876 ms

\- Minimum: 296.841 ms

\- Maximum: 809.335 ms



### Aggregation



Query:



`MATCH (n:User) RETURN count(n)`



\- Successful iterations: 100/100

\- p50: 337.121 ms

\- p95: 631.054 ms

\- Mean: 397.213 ms

\- Minimum: 267.996 ms

\- Maximum: 1,164.242 ms



## Traversal Results



### 1-Hop Traversal



\- 100 successful measurement iterations

\- p50: 388.605 ms

\- p95: 636.645 ms



### 2-Hop Traversal



\- 100 successful measurement iterations

\- p50: 377.982 ms

\- p95: 886.381 ms



### 3-Hop Traversal



The 3-hop workload could not be completed reliably.



The database connection became unavailable during the workload and returned:



`ServiceUnavailable: Connection ... closed with incomplete handshake response`



This failure is retained in the benchmark results and is not hidden.



The failure may be related to resource limitations, connection behavior, workload complexity, or network conditions of the tested environment. No conclusion about the underlying database implementation is made from this single failed run.



See:



\- `results/cognodb\_3hop\_failure.json`

\- `results/cognodb\_query\_results\_failed-run.json`



## Mixed Read/Write Workload



Configuration:



\- Concurrent clients: 10

\- Target read mix: 80%

\- Target write mix: 20%

\- Duration: approximately 60 seconds



Results:



\- Successful reads: 1,269

\- Successful writes: 362

\- Failed reads: 0

\- Failed writes: 0

\- Total successful operations: 1,631

\- Total failed operations: 0

\- Throughput: 27.044 operations/second

\- Observed read mix: 77.81%

\- Observed write mix: 22.19%

\- p50 latency: 308.494 ms

\- p95 latency: 659.966 ms

\- Mean latency: 368.921 ms



## Result Files



CognoDB benchmark results are stored under `results/`.



Important files:



\- `results/cognodb\_safe\_results.json`

\- `results/cognodb\_mixed\_workload.json`

\- `results/cognodb\_3hop\_failure.json`

\- `results/cognodb\_query\_results\_failed-run.json`



## Reproducibility



The benchmark scripts are available in:



```text

benchmark/

scripts/


