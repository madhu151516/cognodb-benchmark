import os
import time
import random
import statistics
import json
from datetime import datetime, timezone

from dotenv import load_dotenv
from neo4j import GraphDatabase


load_dotenv()

URI = os.getenv("COGNODB_URI")
USERNAME = os.getenv("COGNODB_USER")
PASSWORD = os.getenv("COGNODB_PASSWORD")

ITERATIONS = 100
WARMUP = 20

random.seed(42)


driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD),
    connection_timeout=30,
    connection_acquisition_timeout=30,
    max_connection_lifetime=300
)

driver.verify_connectivity()

print("=" * 70)
print("COGNODB SAFE QUERY BENCHMARK")
print("=" * 70)

print("Connected successfully.")


# ---------------------------------------------------------
# START NODES
# ---------------------------------------------------------

with driver.session() as session:

    result = session.run(
        """
        MATCH (n:User)
        RETURN n.id AS id
        LIMIT 1000
        """
    )

    start_nodes = [
        record["id"]
        for record in result
    ]


print(
    f"Start nodes: {len(start_nodes)}"
)


# ---------------------------------------------------------
# PERCENTILE
# ---------------------------------------------------------

def percentile(values, p):

    values = sorted(values)

    if not values:
        return None

    index = (len(values) - 1) * p

    lower = int(index)

    upper = min(
        lower + 1,
        len(values) - 1
    )

    weight = index - lower

    return (
        values[lower] * (1 - weight)
        + values[upper] * weight
    )


# ---------------------------------------------------------
# RUN
# ---------------------------------------------------------

def run_query(query, parameters=None):

    start = time.perf_counter()

    with driver.session() as session:

        result = session.run(
            query,
            parameters or {}
        )

        list(result)

    end = time.perf_counter()

    return (end - start) * 1000


# ---------------------------------------------------------
# BENCHMARK
# ---------------------------------------------------------

def benchmark(name, query, parameter_function=None):

    print("\n" + "-" * 70)
    print(name)

    print(
        f"Warm-up: {WARMUP}"
    )

    for _ in range(WARMUP):

        node_id = random.choice(
            start_nodes
        )

        parameters = {}

        if parameter_function:
            parameters = parameter_function(
                node_id
            )

        run_query(
            query,
            parameters
        )


    print(
        f"Measurement: {ITERATIONS}"
    )

    latencies = []

    for i in range(ITERATIONS):

        node_id = random.choice(
            start_nodes
        )

        parameters = {}

        if parameter_function:
            parameters = parameter_function(
                node_id
            )

        try:

            latency = run_query(
                query,
                parameters
            )

            latencies.append(
                latency
            )

        except Exception as error:

            print(
                f"ERROR at iteration {i + 1}: "
                f"{type(error).__name__}"
            )

            print(error)

            break


        if (i + 1) % 25 == 0:

            print(
                f"Completed {i + 1}/{ITERATIONS}"
            )


    if not latencies:

        print("No successful measurements.")

        return {
            "metric": name,
            "status": "failed",
            "successful_iterations": 0,
            "p50_ms": None,
            "p95_ms": None
        }


    result = {

        "metric": name,

        "status": "completed"
        if len(latencies) == ITERATIONS
        else "partial",

        "successful_iterations":
            len(latencies),

        "requested_iterations":
            ITERATIONS,

        "p50_ms":
            round(
                percentile(latencies, 0.50),
                3
            ),

        "p95_ms":
            round(
                percentile(latencies, 0.95),
                3
            ),

        "min_ms":
            round(min(latencies), 3),

        "max_ms":
            round(max(latencies), 3),

        "mean_ms":
            round(
                statistics.mean(latencies),
                3
            )
    }


    print(
        f"p50 = {result['p50_ms']} ms"
    )

    print(
        f"p95 = {result['p95_ms']} ms"
    )

    return result


# ---------------------------------------------------------
# RESULTS
# ---------------------------------------------------------

results = []


# ---------------------------------------------------------
# POINT LOOKUP
# ---------------------------------------------------------

point_query = """
MATCH (n:User {id: $id})
RETURN n.id
"""

results.append(
    benchmark(
        "Point lookup",
        point_query,
        lambda node_id: {
            "id": node_id
        }
    )
)


# ---------------------------------------------------------
# FILTERED LOOKUP
# ---------------------------------------------------------

filtered_query = """
MATCH (n:User)
WHERE n.id >= $min_id
AND n.id < $max_id
RETURN count(n) AS matches
"""


def filtered_parameters(node_id):

    return {
        "min_id": max(
            0,
            node_id - 10
        ),

        "max_id": node_id + 10
    }


results.append(
    benchmark(
        "Filtered lookup",
        filtered_query,
        filtered_parameters
    )
)


# ---------------------------------------------------------
# AGGREGATION
# ---------------------------------------------------------

aggregation_query = """
MATCH (n:User)
RETURN count(n) AS total_users
"""

results.append(
    benchmark(
        "Aggregation - count users",
        aggregation_query
    )
)


# ---------------------------------------------------------
# COUNTS
# ---------------------------------------------------------

with driver.session() as session:

    node_count = session.run(
        """
        MATCH (n:User)
        RETURN count(n) AS count
        """
    ).single()["count"]


    relationship_count = session.run(
        """
        MATCH ()-[r]->()
        RETURN count(r) AS count
        """
    ).single()["count"]


# ---------------------------------------------------------
# SAVE
# ---------------------------------------------------------

output = {

    "database": "CognoDB",

    "timestamp_utc":
        datetime.now(
            timezone.utc
        ).isoformat(),

    "dataset": {

        "nodes": node_count,

        "relationships":
            relationship_count
    },

    "benchmark": {

        "warmup_iterations":
            WARMUP,

        "measurement_iterations":
            ITERATIONS,

        "seed": 42
    },

    "results": results
}


os.makedirs(
    "results",
    exist_ok=True
)


with open(
    "results/cognodb_remaining_results.json",
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        output,
        f,
        indent=2
    )


print("\n" + "=" * 70)
print("SAFE QUERY BENCHMARK COMPLETE")
print("=" * 70)

print(
    f"Nodes: {node_count}"
)

print(
    f"Relationships: {relationship_count}"
)

print(
    "Saved: results/cognodb_remaining_results.json"
)


driver.close()