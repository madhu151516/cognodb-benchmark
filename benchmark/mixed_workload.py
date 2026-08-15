import os
import time
import random
import threading
import statistics
import json
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from dotenv import load_dotenv
from neo4j import GraphDatabase


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

load_dotenv()

URI = os.getenv("COGNODB_URI")
USERNAME = os.getenv("COGNODB_USER")
PASSWORD = os.getenv("COGNODB_PASSWORD")

CLIENTS = 10
DURATION_SECONDS = 60

# 80% reads, 20% writes
READ_PERCENT = 80

random.seed(42)


# ---------------------------------------------------------
# CONNECT
# ---------------------------------------------------------

print("=" * 70)
print("COGNODB MIXED READ/WRITE BENCHMARK")
print("=" * 70)

print("\nConfiguration:")
print(f"Clients: {CLIENTS}")
print(f"Duration: {DURATION_SECONDS} seconds")
print(f"Read/Write mix: {READ_PERCENT}/{100 - READ_PERCENT}")

driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD),
    max_connection_pool_size=CLIENTS + 5
)

driver.verify_connectivity()

print("\nSUCCESS: Connected to CognoDB")


# ---------------------------------------------------------
# GET EXISTING NODE IDS
# ---------------------------------------------------------

with driver.session() as session:

    records = session.run(
        """
        MATCH (n:User)
        RETURN n.id AS id
        LIMIT 1000
        """
    )

    start_nodes = [record["id"] for record in records]


print(f"Start nodes available: {len(start_nodes)}")

if not start_nodes:
    print("ERROR: No User nodes found.")
    driver.close()
    raise SystemExit(1)


# ---------------------------------------------------------
# SHARED STATISTICS
# ---------------------------------------------------------

lock = threading.Lock()

successful_reads = 0
successful_writes = 0

failed_reads = 0
failed_writes = 0

latencies = []

stop_event = threading.Event()


# ---------------------------------------------------------
# READ OPERATION
# ---------------------------------------------------------

def read_operation(session, node_id):

    query = """
    MATCH (n:User {id: $id})-[r]-(neighbor)
    RETURN count(neighbor) AS neighbors
    """

    start = time.perf_counter()

    session.run(
        query,
        {"id": node_id}
    ).consume()

    end = time.perf_counter()

    return (end - start) * 1000


# ---------------------------------------------------------
# WRITE OPERATION
# ---------------------------------------------------------

def write_operation(session, worker_id):

    # Use a temporary benchmark node.
    node_id = f"benchmark_{worker_id}_{time.time_ns()}"

    query = """
    CREATE (n:BenchmarkNode {
        id: $id,
        created_at: $created_at
    })
    """

    start = time.perf_counter()

    session.run(
        query,
        {
            "id": node_id,
            "created_at": time.time()
        }
    ).consume()

    end = time.perf_counter()

    return (end - start) * 1000


# ---------------------------------------------------------
# WORKER
# ---------------------------------------------------------

def worker(worker_id):

    global successful_reads
    global successful_writes
    global failed_reads
    global failed_writes

    local_random = random.Random(42 + worker_id)

    while not stop_event.is_set():

        is_read = local_random.randint(1, 100) <= READ_PERCENT

        try:

            with driver.session() as session:

                if is_read:

                    node_id = local_random.choice(start_nodes)

                    latency = read_operation(
                        session,
                        node_id
                    )

                    with lock:
                        successful_reads += 1
                        latencies.append(latency)

                else:

                    latency = write_operation(
                        session,
                        worker_id
                    )

                    with lock:
                        successful_writes += 1
                        latencies.append(latency)

        except Exception:

            with lock:

                if is_read:
                    failed_reads += 1
                else:
                    failed_writes += 1


# ---------------------------------------------------------
# WARMUP
# ---------------------------------------------------------

print("\nWarm-up: 10 seconds")

warmup_stop = threading.Event()


def warmup_worker():

    local_random = random.Random()

    while not warmup_stop.is_set():

        try:

            with driver.session() as session:

                node_id = local_random.choice(start_nodes)

                read_operation(
                    session,
                    node_id
                )

        except Exception:
            pass


warmup_threads = []

for _ in range(CLIENTS):

    thread = threading.Thread(
        target=warmup_worker
    )

    thread.start()

    warmup_threads.append(thread)


time.sleep(10)

warmup_stop.set()

for thread in warmup_threads:
    thread.join()

print("Warm-up completed.")


# ---------------------------------------------------------
# MEASUREMENT
# ---------------------------------------------------------

print(
    f"\nMeasurement: {DURATION_SECONDS} seconds "
    f"with {CLIENTS} concurrent clients"
)

start_time = time.perf_counter()

with ThreadPoolExecutor(
    max_workers=CLIENTS
) as executor:

    futures = [
        executor.submit(worker, i)
        for i in range(CLIENTS)
    ]

    time.sleep(DURATION_SECONDS)

    stop_event.set()

    for future in as_completed(futures):
        try:
            future.result()
        except Exception:
            pass


end_time = time.perf_counter()

actual_duration = end_time - start_time


# ---------------------------------------------------------
# CALCULATE RESULTS
# ---------------------------------------------------------

successful_total = (
    successful_reads +
    successful_writes
)

failed_total = (
    failed_reads +
    failed_writes
)

total_operations = (
    successful_total +
    failed_total
)

throughput = (
    successful_total / actual_duration
    if actual_duration > 0
    else 0
)

read_write_ratio = (
    successful_reads / successful_total * 100
    if successful_total > 0
    else 0
)

if latencies:

    sorted_latencies = sorted(latencies)

    p50_index = int(
        (len(sorted_latencies) - 1) * 0.50
    )

    p95_index = int(
        (len(sorted_latencies) - 1) * 0.95
    )

    p50 = sorted_latencies[p50_index]
    p95 = sorted_latencies[p95_index]

    average_latency = statistics.mean(
        sorted_latencies
    )

else:

    p50 = None
    p95 = None
    average_latency = None


# ---------------------------------------------------------
# CLEANUP TEMPORARY WRITE NODES
# ---------------------------------------------------------

print("\nCleaning temporary benchmark nodes...")

try:

    with driver.session() as session:

        result = session.run(
            """
            MATCH (n:BenchmarkNode)
            WITH n LIMIT 10000
            DETACH DELETE n
            RETURN count(n) AS deleted
            """
        )

        deleted = result.single()["deleted"]

        print(
            f"Temporary nodes deleted: {deleted}"
        )

except Exception as error:

    print(
        "WARNING: Cleanup failed:",
        type(error).__name__,
        str(error)
    )


# ---------------------------------------------------------
# RESULTS
# ---------------------------------------------------------

result = {

    "database": "CognoDB",

    "timestamp_utc":
        datetime.utcnow().isoformat(),

    "workload": {

        "clients": CLIENTS,

        "duration_seconds":
            round(actual_duration, 3),

        "target_read_percent":
            READ_PERCENT,

        "target_write_percent":
            100 - READ_PERCENT

    },

    "operations": {

        "successful_reads":
            successful_reads,

        "successful_writes":
            successful_writes,

        "failed_reads":
            failed_reads,

        "failed_writes":
            failed_writes,

        "successful_total":
            successful_total,

        "failed_total":
            failed_total

    },

    "performance": {

        "throughput_ops_per_second":
            round(throughput, 3),

        "observed_read_percent":
            round(read_write_ratio, 2),

        "observed_write_percent":
            round(
                100 - read_write_ratio,
                2
            ),

        "p50_ms":
            round(p50, 3)
            if p50 is not None
            else None,

        "p95_ms":
            round(p95, 3)
            if p95 is not None
            else None,

        "mean_ms":
            round(average_latency, 3)
            if average_latency is not None
            else None

    }

}


# ---------------------------------------------------------
# SAVE
# ---------------------------------------------------------

os.makedirs(
    "results",
    exist_ok=True
)

output_file = (
    "results/cognodb_mixed_workload.json"
)

with open(
    output_file,
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        result,
        file,
        indent=2
    )


# ---------------------------------------------------------
# PRINT SUMMARY
# ---------------------------------------------------------

print("\n" + "=" * 70)
print("MIXED WORKLOAD COMPLETE")
print("=" * 70)

print(
    f"Successful reads:     {successful_reads}"
)

print(
    f"Successful writes:    {successful_writes}"
)

print(
    f"Failed reads:         {failed_reads}"
)

print(
    f"Failed writes:        {failed_writes}"
)

print(
    f"Total successful:     {successful_total}"
)

print(
    f"Throughput:           {throughput:.3f} ops/sec"
)

print(
    f"Observed read mix:    {read_write_ratio:.2f}%"
)

print(
    f"Observed write mix:   {100 - read_write_ratio:.2f}%"
)

print(
    f"p50 latency:          {p50:.3f} ms"
    if p50 is not None
    else "p50 latency:          N/A"
)

print(
    f"p95 latency:          {p95:.3f} ms"
    if p95 is not None
    else "p95 latency:          N/A"
)

print(
    f"\nSaved: {output_file}"
)

print("=" * 70)

driver.close()