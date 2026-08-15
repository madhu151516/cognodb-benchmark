import json

with open("results/cognodb_query_results.json", "r") as f:
    cognodb = json.load(f)

with open("results/neo4j_query_results.json", "r") as f:
    neo4j = json.load(f)

c_results = cognodb["results"]
n_results = neo4j["results"]

print("=" * 90)
print("COGNODB vs NEO4J BENCHMARK COMPARISON")
print("=" * 90)

print()
print("DATABASE SIZE")
print("-" * 90)

print(f"CognoDB Nodes:          {cognodb['dataset']['nodes']}")
print(f"Neo4j Nodes:            {neo4j['dataset']['nodes']}")
print(f"CognoDB Relationships:  {cognodb['dataset']['relationships']}")
print(f"Neo4j Relationships:    {neo4j['dataset']['relationships']}")

print()
print("=" * 90)
print("P50 LATENCY COMPARISON")
print("=" * 90)

print(
    f"{'QUERY':<28}"
    f"{'COGNODB':>15}"
    f"{'NEO4J':>15}"
    f"{'WINNER':>15}"
    f"{'DIFFERENCE':>15}"
)

print("-" * 90)

cognodb_wins = 0
neo4j_wins = 0

for c, n in zip(c_results, n_results):

    metric = c["metric"]

    c_p50 = c["p50_ms"]
    n_p50 = n["p50_ms"]

    if c_p50 < n_p50:
        winner = "CognoDB"
        cognodb_wins += 1
        difference = ((n_p50 - c_p50) / n_p50) * 100
    elif n_p50 < c_p50:
        winner = "Neo4j"
        neo4j_wins += 1
        difference = ((c_p50 - n_p50) / c_p50) * 100
    else:
        winner = "Tie"
        difference = 0

    print(
        f"{metric:<28}"
        f"{c_p50:>15.3f}"
        f"{n_p50:>15.3f}"
        f"{winner:>15}"
        f"{difference:>14.2f}%"
    )

print("-" * 90)

print()
print("P95 LATENCY COMPARISON")
print("-" * 90)

print(
    f"{'QUERY':<28}"
    f"{'COGNODB':>15}"
    f"{'NEO4J':>15}"
    f"{'WINNER':>15}"
)

print("-" * 90)

for c, n in zip(c_results, n_results):

    metric = c["metric"]

    c_p95 = c["p95_ms"]
    n_p95 = n["p95_ms"]

    if c_p95 < n_p95:
        winner = "CognoDB"
    elif n_p95 < c_p95:
        winner = "Neo4j"
    else:
        winner = "Tie"

    print(
        f"{metric:<28}"
        f"{c_p95:>15.3f}"
        f"{n_p95:>15.3f}"
        f"{winner:>15}"
    )

print()
print("=" * 90)
print("FINAL SUMMARY")
print("=" * 90)

print(f"CognoDB wins: {cognodb_wins}")
print(f"Neo4j wins:   {neo4j_wins}")

if cognodb_wins > neo4j_wins:
    print("Overall query count winner: CognoDB")
elif neo4j_wins > cognodb_wins:
    print("Overall query count winner: Neo4j")
else:
    print("Overall query count winner: Tie")

print("=" * 90)