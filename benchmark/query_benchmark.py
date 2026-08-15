import os
import time
import random
import statistics
import json
from datetime import datetime, timezone

from dotenv import load_dotenv
from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable, SessionExpired, TransientError


# =========================================================
# CONFIGURATION
# =========================================================

load_dotenv()

URI = os.getenv("COGNODB_URI")
USERNAME = os.getenv("COGNODB_USER")
PASSWORD = os.getenv("COGNODB_PASSWORD")

ITERATIONS = 100
WARMUP_ITERATIONS = 20

random.seed(42)


# =========================================================
# BASIC VALIDATION
# =========================================================

if not URI or not USERNAME or not PASSWORD:
    print("ERROR: Missing CognoDB environment variables.")
    print("Required:")
    print("  COGNODB_URI")
    print("  COGNODB_USER")
    print("  COGNODB_PASSWORD")
    raise SystemExit(1)


# =========================================================
# CONNECT
# =========================================================

print("=" * 70)
print("COGNODB QUERY BENCHMARK")
print("=" * 70)

print("\nConnecting to CognoDB...")

driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD),
    connection_timeout=30,
    connection_acquisition_timeout=30,
    max_connection_lifetime=300
)

try:
    driver.verify_connectivity()
    print("SUCCESS: Connected to CognoDB!")
except Exception as error:
    print("ERROR: Could not connect to CognoDB.")
    print(error)
    driver.close()
    raise SystemExit(1)


# =========================================================
# GET START NODES
# =========================================================

try:

    with driver.session() as session:

        result = session.run(
            """
            MATCH (n:User)
            RETURN n.id AS id
            LIMIT 1000
            """
        )

        start_nodes = [record["id"] for record in result]

except Exception as error:

    print("ERROR: Could not retrieve start nodes.")
    print(error)

    driver.close()
    raise SystemExit(1)


print(f"Start nodes available: {len(start_nodes)}")


if not start_nodes:

    print("ERROR: No User nodes found.")

    driver.close()
    raise SystemExit(1)


# =========================================================
# PERCENTILE
# =========================================================

def percentile(values, p):

    if not values:
        return None

    values = sorted(values)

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


# =========================================================
# RUN QUERY
# =========================================================

def run_query(query, parameters=None):

    start = time.perf_counter()

    with driver.session() as session:

        result = session.run(
            query,
            parameters or {}
        )

        # Consume the complete result.
        list(result)

    end = time.perf_counter()

    return (end - start) * 1000


# =========================================================
# SAFE QUERY
# =========================================================

def safe_run_query(query, parameters=None):

    try:

        latency = run_query(
            query,
            parameters
        )

        return {
            "success": True,
            "latency_ms": latency,
            "error": None
        }

    except (
        ServiceUnavailable,
        SessionExpired,
        TransientError,
        OSError
    ) as error:

        return {
            "success": False,
            "latency_ms": None,
            "error": f"{type(error).__name__}: {error}"
        }

    except Exception as error:

        return {
            "success": False,
            "latency_ms": None,
            "error": f"{type(error).__name__}: {error}"
        }


# =========================================================
# BENCHMARK QUERY
# =========================================================

def benchmark_query(name, query, parameters_func):

    print("\n" + "-" * 70)
    print(f"Running: {name}")

    # -----------------------------------------------------
    # WARM-UP
    # -----------------------------------------------------

    print(
        f"Warm-up: {WARMUP_ITERATIONS} iterations"
    )

    warmup_failures = 0

    for _ in range(WARMUP_ITERATIONS):

        node_id = random.choice(start_nodes)

        parameters = parameters_func(node_id)

        result = safe_run_query(
            query,
            parameters
        )

        if not result["success"]:

            warmup_failures += 1

            print(
                "  Warm-up query failed."
            )

            break


    # -----------------------------------------------------
    # MEASUREMENTS
    # -----------------------------------------------------

    print(
        f"Measurement: {ITERATIONS} iterations"
    )

    latencies = []

    failures = []

    for i in range(ITERATIONS):

        node_id = random.choice(start_nodes)

        parameters = parameters_func(node_id)

        result = safe_run_query(
            query,
            parameters
        )

        if result["success"]:

            latencies.append(
                result["latency_ms"]
            )

        else:

            failures.append(
                result["error"]
            )

            print(
                f"  Query failed at iteration "
                f"{i + 1}/{ITERATIONS}"
            )

            # A database connection can become invalid
            # after a service-side failure.
            # Try to verify connectivity before continuing.
            try:

                driver.verify_connectivity()

            except Exception:

                print(
                    "  Connection unavailable. "
                    "Stopping this workload."
                )

                break


        if (i + 1) % 25 == 0:

            print(
                f"  Completed {i + 1}/{ITERATIONS}"
            )


    # -----------------------------------------------------
    # RESULT
    # -----------------------------------------------------

    result_data = {
        "metric": name,
        "requested_iterations": ITERATIONS,
        "successful_iterations": len(latencies),
        "failed_iterations": len(failures),
        "warmup_iterations": WARMUP_ITERATIONS,
        "warmup_failures": warmup_failures,
    }


    if latencies:

        result_data.update(
            {
                "status": "completed_with_possible_failures"
                if failures
                else "completed",

                "p50_ms": round(
                    percentile(latencies, 0.50),
                    3
                ),

                "p95_ms": round(
                    percentile(latencies, 0.95),
                    3
                ),

                "min_ms": round(
                    min(latencies),
                    3
                ),

                "max_ms": round(
                    max(latencies),
                    3
                ),

                "mean_ms": round(
                    statistics.mean(latencies),
                    3
                )
            }
        )

        print(
            f"  Successful: {len(latencies)}"
        )

        print(
            f"  Failed: {len(failures)}"
        )

        print(
            f"  p50 = {result_data['p50_ms']} ms | "
            f"p95 = {result_data['p95_ms']} ms"
        )

    else:

        result_data.update(
            {
                "status": "failed",
                "p50_ms": None,
                "p95_ms": None,
                "min_ms": None,
                "max_ms": None,
                "mean_ms": None
            }
        )

        print(
            "  No successful measurements."
        )


    if failures:

        # Keep only the first few errors so the JSON
        # does not become unnecessarily large.
        result_data["errors"] = failures[:5]

        print(
            "  First error:"
        )

        print(
            f"  {failures[0]}"
        )


    return result_data


# =========================================================
# RESULTS
# =========================================================

results = []


# =========================================================
# 1-HOP TRAVERSAL
# =========================================================

query_1hop = """
MATCH (start:User {id: $id})-[*1..1]-(n)
RETURN count(n) AS neighbors
"""

results.append(
    benchmark_query(
        "1-hop traversal",
        query_1hop,
        lambda node_id: {
            "id": node_id
        }
    )
)


# =========================================================
# 2-HOP TRAVERSAL
# =========================================================

query_2hop = """
MATCH (start:User {id: $id})-[*2..2]-(n)
RETURN count(n) AS neighbors
"""

results.append(
    benchmark_query(
        "2-hop traversal",
        query_2hop,
        lambda node_id: {
            "id": node_id
        }
    )
)


# =========================================================
# 3-HOP TRAVERSAL
# =========================================================

query_3hop = """
MATCH (start:User {id: $id})-[*3..3]-(n)
RETURN count(n) AS neighbors
"""

results.append(
    benchmark_query(
        "3-hop traversal",
        query_3hop,
        lambda node_id: {
            "id": node_id
        }
    )
)


# =========================================================
# POINT LOOKUP
# =========================================================

query_point = """
MATCH (n:User {id: $id})
RETURN n.id
"""

results.append(
    benchmark_query(
        "Point lookup",
        query_point,
        lambda node_id: {
            "id": node_id
        }
    )
)


# =========================================================
# FILTERED LOOKUP
# =========================================================

query_filtered = """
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
    benchmark_query(
        "Filtered lookup",
        query_filtered,
        filtered_parameters
    )
)


# =========================================================
# AGGREGATION
# =========================================================

query_aggregation = """
MATCH (n:User)
RETURN count(n) AS total_users
"""

print("\n" + "-" * 70)
print("Running: Aggregation - count users")

aggregation_latencies = []
aggregation_failures = []

print(
    f"Warm-up: {WARMUP_ITERATIONS} iterations"
)

for _ in range(WARMUP_ITERATIONS):

    result = safe_run_query(
        query_aggregation
    )

    if not result["success"]:

        aggregation_failures.append(
            result["error"]
        )

        break


print(
    f"Measurement: {ITERATIONS} iterations"
)

for i in range(ITERATIONS):

    result = safe_run_query(
        query_aggregation
    )

    if result["success"]:

        aggregation_latencies.append(
            result["latency_ms"]
        )

    else:

        aggregation_failures.append(
            result["error"]
        )

        print(
            f"  Query failed at iteration "
            f"{i + 1}/{ITERATIONS}"
        )

        try:

            driver.verify_connectivity()

        except Exception:

            print(
                "  Connection unavailable. "
                "Stopping aggregation."
            )

            break


    if (i + 1) % 25 == 0:

        print(
            f"  Completed {i + 1}/{ITERATIONS}"
        )


aggregation_result = {
    "metric": "Aggregation - count users",
    "requested_iterations": ITERATIONS,
    "successful_iterations": len(
        aggregation_latencies
    ),
    "failed_iterations": len(
        aggregation_failures
    ),
    "warmup_iterations": WARMUP_ITERATIONS,
    "warmup_failures": 0
}


if aggregation_latencies:

    aggregation_result.update(
        {
            "status": "completed_with_possible_failures"
            if aggregation_failures
            else "completed",

            "p50_ms": round(
                percentile(
                    aggregation_latencies,
                    0.50
                ),
                3
            ),

            "p95_ms": round(
                percentile(
                    aggregation_latencies,
                    0.95
                ),
                3
            ),

            "min_ms": round(
                min(aggregation_latencies),
                3
            ),

            "max_ms": round(
                max(aggregation_latencies),
                3
            ),

            "mean_ms": round(
                statistics.mean(
                    aggregation_latencies
                ),
                3
            )
        }
    )

    print(
        f"  p50 = "
        f"{aggregation_result['p50_ms']} ms | "
        f"p95 = "
        f"{aggregation_result['p95_ms']} ms"
    )

else:

    aggregation_result.update(
        {
            "status": "failed",
            "p50_ms": None,
            "p95_ms": None,
            "min_ms": None,
            "max_ms": None,
            "mean_ms": None
        }
    )


if aggregation_failures:

    aggregation_result["errors"] = (
        aggregation_failures[:5]
    )


results.append(
    aggregation_result
)


# =========================================================
# DATABASE COUNTS
# =========================================================

print("\nChecking database counts...")

try:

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


except Exception as error:

    print(
        "WARNING: Could not retrieve final counts."
    )

    print(error)

    node_count = None
    relationship_count = None


# =========================================================
# SAVE RESULTS
# =========================================================

output = {

    "database": "CognoDB",

    "timestamp_utc": datetime.now(
        timezone.utc
    ).isoformat(),

    "dataset": {

        "nodes": node_count,

        "relationships": relationship_count
    },

    "benchmark": {

        "warmup_iterations":
            WARMUP_ITERATIONS,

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


output_file = (
    "results/cognodb_query_results.json"
)


with open(
    output_file,
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        output,
        file,
        indent=2
    )


# =========================================================
# FINISH
# =========================================================

print("\n" + "=" * 70)
print("COGNODB QUERY BENCHMARK FINISHED")
print("=" * 70)

print(
    f"\nNodes: {node_count}"
)

print(
    f"Relationships: {relationship_count}"
)

print(
    "\nResults saved to:"
)

print(
    output_file
)

driver.close()