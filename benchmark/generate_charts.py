import json
import os
import matplotlib.pyplot as plt


# =========================================================
# LOAD MASTER RESULTS
# =========================================================

INPUT_FILE = "results/master_comparison.json"
OUTPUT_DIR = "results/charts"

os.makedirs(OUTPUT_DIR, exist_ok=True)

with open(INPUT_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)


query_results = data["query_comparison"]["results"]
mixed = data["mixed_workload_comparison"]


# =========================================================
# 1. QUERY P50 LATENCY
# =========================================================

queries = [x["metric"] for x in query_results]
cognodb_p50 = [x["cognodb_p50_ms"] for x in query_results]
neo4j_p50 = [x["neo4j_p50_ms"] for x in query_results]

x = range(len(queries))
width = 0.35

plt.figure(figsize=(12, 6))

plt.bar(
    [i - width / 2 for i in x],
    cognodb_p50,
    width,
    label="CognoDB"
)

plt.bar(
    [i + width / 2 for i in x],
    neo4j_p50,
    width,
    label="Neo4j"
)

plt.xticks(x, queries, rotation=20, ha="right")
plt.ylabel("P50 Latency (ms)")
plt.title("Query Benchmark — P50 Latency")
plt.legend()
plt.tight_layout()

plt.savefig(
    f"{OUTPUT_DIR}/query_p50_comparison.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()


# =========================================================
# 2. QUERY P95 LATENCY
# =========================================================

cognodb_p95 = [x["cognodb_p95_ms"] for x in query_results]
neo4j_p95 = [x["neo4j_p95_ms"] for x in query_results]

plt.figure(figsize=(12, 6))

plt.bar(
    [i - width / 2 for i in x],
    cognodb_p95,
    width,
    label="CognoDB"
)

plt.bar(
    [i + width / 2 for i in x],
    neo4j_p95,
    width,
    label="Neo4j"
)

plt.xticks(x, queries, rotation=20, ha="right")
plt.ylabel("P95 Latency (ms)")
plt.title("Query Benchmark — P95 Latency")
plt.legend()
plt.tight_layout()

plt.savefig(
    f"{OUTPUT_DIR}/query_p95_comparison.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()


# =========================================================
# 3. MIXED WORKLOAD THROUGHPUT
# =========================================================

systems = ["CognoDB", "Neo4j"]

throughput = [
    mixed["throughput"]["cognodb_ops_sec"],
    mixed["throughput"]["neo4j_ops_sec"]
]

plt.figure(figsize=(8, 6))

plt.bar(systems, throughput)

plt.ylabel("Operations / Second")
plt.title("Mixed Read/Write Workload — Throughput")

plt.tight_layout()

plt.savefig(
    f"{OUTPUT_DIR}/mixed_throughput.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()


# =========================================================
# 4. MIXED WORKLOAD P50 LATENCY
# =========================================================

p50 = [
    mixed["p50_latency"]["cognodb_ms"],
    mixed["p50_latency"]["neo4j_ms"]
]

plt.figure(figsize=(8, 6))

plt.bar(systems, p50)

plt.ylabel("Latency (ms)")
plt.title("Mixed Read/Write Workload — P50 Latency")

plt.tight_layout()

plt.savefig(
    f"{OUTPUT_DIR}/mixed_p50_latency.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()


# =========================================================
# 5. MIXED WORKLOAD P95 LATENCY
# =========================================================

p95 = [
    mixed["p95_latency"]["cognodb_ms"],
    mixed["p95_latency"]["neo4j_ms"]
]

plt.figure(figsize=(8, 6))

plt.bar(systems, p95)

plt.ylabel("Latency (ms)")
plt.title("Mixed Read/Write Workload — P95 Latency")

plt.tight_layout()

plt.savefig(
    f"{OUTPUT_DIR}/mixed_p95_latency.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()


# =========================================================
# 6. QUERY WIN COUNT
# =========================================================

wins = [
    data["query_comparison"]["cognodb_wins"],
    data["query_comparison"]["neo4j_wins"]
]

plt.figure(figsize=(8, 6))

plt.bar(systems, wins)

plt.ylabel("Number of Query Wins")
plt.title("Query Benchmark — P50 Win Count")

plt.tight_layout()

plt.savefig(
    f"{OUTPUT_DIR}/query_win_count.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()


print("=" * 70)
print("CHART GENERATION COMPLETE")
print("=" * 70)
print()
print(f"Charts saved to: {OUTPUT_DIR}")
print()
print("Generated:")
print("  query_p50_comparison.png")
print("  query_p95_comparison.png")
print("  mixed_throughput.png")
print("  mixed_p50_latency.png")
print("  mixed_p95_latency.png")
print("  query_win_count.png")
print("=" * 70)