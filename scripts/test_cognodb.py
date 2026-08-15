import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

URI = os.getenv("COGNODB_URI")
USERNAME = os.getenv("COGNODB_USER")
PASSWORD = os.getenv("COGNODB_PASSWORD")

print("Testing CognoDB connection...")
print("URI:", URI)
print("Username:", USERNAME)

if not URI or not USERNAME or not PASSWORD:
    print("ERROR: CognoDB environment variables are missing.")
    raise SystemExit(1)

driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)

try:
    driver.verify_connectivity()
    print("SUCCESS: Connected to CognoDB!")

    with driver.session() as session:

        result = session.run("RETURN 1 AS test")
        record = result.single()

        print("Cypher test result:", record["test"])

        session.run("""
            CREATE (n:BenchmarkTest {name: 'CognoDB Test'})
        """)

        print("SUCCESS: Test node created.")

        result = session.run("""
            MATCH (n:BenchmarkTest {name: 'CognoDB Test'})
            RETURN count(n) AS count
        """)

        record = result.single()

        print("Test node count:", record["count"])

        session.run("""
            MATCH (n:BenchmarkTest {name: 'CognoDB Test'})
            DELETE n
        """)

        print("SUCCESS: Test node deleted.")

    print()
    print("===================================")
    print("COGNODB TEST COMPLETED SUCCESSFULLY")
    print("===================================")

except Exception as e:
    print()
    print("===================================")
    print("COGNODB CONNECTION FAILED")
    print("===================================")
    print("Error:", e)

finally:
    driver.close()