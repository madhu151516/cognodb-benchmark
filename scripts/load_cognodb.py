import os
import time
import pandas as pd
from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load environment variables
load_dotenv()

URI = os.getenv("COGNODB_URI")
USER = os.getenv("COGNODB_USER")
PASSWORD = os.getenv("COGNODB_PASSWORD")

DATASET = "data/raw/musae_git_edges.csv"

BATCH_SIZE = 1000


def connect():
    print("Connecting to CognoDB...")
    print(f"URI: {URI}")

    driver = GraphDatabase.driver(
        URI,
        auth=(USER, PASSWORD)
    )

    driver.verify_connectivity()

    print("SUCCESS: Connected to CognoDB!")
    return driver


def clear_database(driver):
    print("\nClearing existing test data...")

    with driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n").consume()

    print("Database cleared.")


def create_constraint(driver):
    print("\nCreating node ID constraint...")

    with driver.session() as session:
        session.run("""
            CREATE CONSTRAINT user_id_unique IF NOT EXISTS
            FOR (u:User)
            REQUIRE u.id IS UNIQUE
        """).consume()

    print("Constraint created/verified.")


def load_nodes(driver, node_ids):
    print("\nLoading nodes...")

    start = time.perf_counter()

    node_ids = list(node_ids)

    with driver.session() as session:

        for i in range(0, len(node_ids), BATCH_SIZE):
            batch = node_ids[i:i + BATCH_SIZE]

            session.run("""
                UNWIND $ids AS node_id
                MERGE (:User {id: node_id})
            """, ids=batch).consume()

            loaded = min(i + BATCH_SIZE, len(node_ids))

            if loaded % 5000 == 0 or loaded == len(node_ids):
                print(f"Nodes loaded: {loaded}/{len(node_ids)}")

    elapsed = time.perf_counter() - start

    rate = len(node_ids) / elapsed

    print(f"\nNode loading completed.")
    print(f"Node load time: {elapsed:.3f} seconds")
    print(f"Node throughput: {rate:.2f} nodes/sec")

    return elapsed


def load_relationships(driver, edges):
    print("\nLoading relationships...")

    start = time.perf_counter()

    records = edges.to_dict("records")

    with driver.session() as session:

        for i in range(0, len(records), BATCH_SIZE):

            batch = records[i:i + BATCH_SIZE]

            session.run("""
                UNWIND $rows AS row

                MATCH (a:User {id: row.id_1})
                MATCH (b:User {id: row.id_2})

                MERGE (a)-[:CONNECTED_TO]->(b)
            """, rows=batch).consume()

            loaded = min(i + BATCH_SIZE, len(records))

            if loaded % 10000 == 0 or loaded == len(records):
                print(
                    f"Relationships loaded: "
                    f"{loaded}/{len(records)}"
                )

    elapsed = time.perf_counter() - start

    rate = len(records) / elapsed

    print("\nRelationship loading completed.")
    print(f"Relationship load time: {elapsed:.3f} seconds")
    print(f"Relationship throughput: {rate:.2f} relationships/sec")

    return elapsed


def verify_database(driver):
    print("\nVerifying database...")

    with driver.session() as session:

        node_result = session.run("""
            MATCH (n:User)
            RETURN count(n) AS count
        """).single()

        relationship_result = session.run("""
            MATCH ()-[r:CONNECTED_TO]->()
            RETURN count(r) AS count
        """).single()

    nodes = node_result["count"]
    relationships = relationship_result["count"]

    print(f"Database nodes: {nodes}")
    print(f"Database relationships: {relationships}")

    return nodes, relationships


def main():

    print("=" * 60)
    print("COGNODB DATA LOAD BENCHMARK")
    print("=" * 60)

    print(f"\nDataset: {DATASET}")

    # Read dataset
    print("\nReading CSV...")

    edges = pd.read_csv(DATASET)

    print(f"Rows: {len(edges)}")
    print(f"Columns: {list(edges.columns)}")

    # Collect unique node IDs
    node_ids = set(edges["id_1"]) | set(edges["id_2"])

    print(f"Unique nodes: {len(node_ids)}")
    print(f"Unique relationships: {len(edges)}")

    driver = None

    try:
        driver = connect()

        clear_database(driver)

        create_constraint(driver)

        node_time = load_nodes(
            driver,
            node_ids
        )

        relationship_time = load_relationships(
            driver,
            edges
        )

        nodes, relationships = verify_database(driver)

        total_time = node_time + relationship_time

        print("\n" + "=" * 60)
        print("COGNODB LOAD RESULTS")
        print("=" * 60)

        print(f"Nodes: {nodes}")
        print(f"Relationships: {relationships}")
        print(f"Node load time: {node_time:.3f} sec")
        print(f"Relationship load time: {relationship_time:.3f} sec")
        print(f"Total load time: {total_time:.3f} sec")

        if total_time > 0:
            print(
                f"Overall node throughput: "
                f"{nodes / total_time:.2f} nodes/sec"
            )

            print(
                f"Overall relationship throughput: "
                f"{relationships / total_time:.2f} relationships/sec"
            )

        print("=" * 60)

    except Exception as e:
        print("\nLOAD FAILED")
        print(f"Error: {e}")

    finally:
        if driver:
            driver.close()


if __name__ == "__main__":
    main()