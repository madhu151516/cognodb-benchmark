import os
import time
import pandas as pd
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
USER = os.getenv("NEO4J_USER", "neo4j")
PASSWORD = os.getenv("NEO4J_PASSWORD", "password123")

CSV_FILE = "data/raw/musae_git_edges.csv"

print("=" * 60)
print("NEO4J DATA LOADING")
print("=" * 60)

print(f"Reading CSV: {CSV_FILE}")

df = pd.read_csv(CSV_FILE)

print(f"Rows: {len(df)}")
print(f"Columns: {list(df.columns)}")

nodes = sorted(set(df["id_1"]).union(set(df["id_2"])))

print(f"Unique nodes: {len(nodes)}")
print(f"Unique relationships: {len(df)}")

print("\nConnecting to Neo4j...")

driver = GraphDatabase.driver(
    URI,
    auth=(USER, PASSWORD)
)

driver.verify_connectivity()

print("SUCCESS: Connected to Neo4j!")

with driver.session() as session:

    print("\nClearing existing database...")
    session.run("MATCH (n) DETACH DELETE n")
    print("Database cleared.")

    print("\nCreating node constraint...")

    try:
        session.run(
            "CREATE CONSTRAINT user_id_unique IF NOT EXISTS "
            "FOR (u:User) REQUIRE u.id IS UNIQUE"
        )
        print("Constraint created/verified.")
    except Exception as e:
        print("Constraint warning:", e)

    print("\nLoading nodes...")

    start = time.perf_counter()

    batch_size = 1000

    for i in range(0, len(nodes), batch_size):

        batch = [
            {"id": int(node)}
            for node in nodes[i:i + batch_size]
        ]

        session.run(
            """
            UNWIND $nodes AS node
            MERGE (u:User {id: node.id})
            """,
            nodes=batch
        )

        loaded = min(i + batch_size, len(nodes))

        if loaded % 5000 == 0 or loaded == len(nodes):
            print(f"Nodes loaded: {loaded}/{len(nodes)}")

    node_time = time.perf_counter() - start

    print("\nNode loading completed.")
    print(f"Node load time: {node_time:.3f} seconds")
    print(f"Node throughput: {len(nodes) / node_time:.2f} nodes/sec")

    print("\nLoading relationships...")

    start = time.perf_counter()

    relationships = [
        {
            "source": int(row.id_1),
            "target": int(row.id_2)
        }
        for row in df.itertuples(index=False)
    ]

    for i in range(0, len(relationships), batch_size):

        batch = relationships[i:i + batch_size]

        session.run(
            """
            UNWIND $relationships AS rel
            MATCH (a:User {id: rel.source})
            MATCH (b:User {id: rel.target})
            MERGE (a)-[:CONNECTED_TO]->(b)
            """,
            relationships=batch
        )

        loaded = min(i + batch_size, len(relationships))

        if loaded % 10000 == 0 or loaded == len(relationships):
            print(
                f"Relationships loaded: "
                f"{loaded}/{len(relationships)}"
            )

    relationship_time = time.perf_counter() - start

    print("\nRelationship loading completed.")
    print(
        f"Relationship load time: "
        f"{relationship_time:.3f} seconds"
    )

    print(
        f"Relationship throughput: "
        f"{len(relationships) / relationship_time:.2f} relationships/sec"
    )

    print("\nVerifying database...")

    node_count = session.run(
        "MATCH (n:User) RETURN count(n) AS count"
    ).single()["count"]

    relationship_count = session.run(
        "MATCH ()-[r:CONNECTED_TO]->() RETURN count(r) AS count"
    ).single()["count"]

    print(f"Database nodes: {node_count}")
    print(f"Database relationships: {relationship_count}")

driver.close()

total_time = node_time + relationship_time

print("\n" + "=" * 60)
print("NEO4J LOAD RESULTS")
print("=" * 60)

print(f"Nodes: {node_count}")
print(f"Relationships: {relationship_count}")
print(f"Node load time: {node_time:.3f} sec")
print(f"Relationship load time: {relationship_time:.3f} sec")
print(f"Total load time: {total_time:.3f} sec")

print(
    f"Overall node throughput: "
    f"{node_count / total_time:.2f} nodes/sec"
)

print(
    f"Overall relationship throughput: "
    f"{relationship_count / total_time:.2f} relationships/sec"
)

print("=" * 60)