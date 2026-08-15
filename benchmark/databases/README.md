\# Comparison Database Setup



This benchmark compares CognoDB Cloud with additional graph database

platforms using the same logical dataset and workloads where connectivity

and equivalent resource allocation are available.



\## Dataset



Dataset: GitHub Social Network / MUSAE GitHub dataset



Nodes: 37,700



Relationships: 289,003



Source:

https://networkrepository.com/soc-github.php



Local file:



data/raw/musae\_git\_edges.csv



\## Platforms



| Platform | Planned Resource Tier | Status |

|---|---|---|

| CognoDB Cloud | c0, 0.5 vCPU burst, 512 MB RAM, 1 GiB | Tested |

| Neo4j | Entry/free/self-hosted equivalent | Pending |

| Memgraph | Free/self-hosted equivalent | Pending |

| ArangoDB | Free/self-hosted equivalent | Pending |

| FalkorDB | Free/self-hosted equivalent | Pending |



\## Fairness



The benchmark attempts to use comparable resource limits across platforms.

Where exact resource parity is not possible, the difference is documented

rather than hidden.



The same dataset, client machine, logical workloads and warm-up methodology

are used wherever technically possible.



\## Important Caveat



A platform is only included in numerical comparison after the benchmark has

actually been executed successfully. No benchmark values are invented or

estimated.

