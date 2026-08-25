import csv
import json
import time

from databases.neo4j.connection import driver


NODES_FILE = "data/wiki_vote/nodes.csv"
RELATIONSHIPS_FILE = "data/wiki_vote/relationships.csv"

NODE_BATCH_SIZE = 500
RELATIONSHIP_BATCH_SIZE = 1000

EXPECTED_NODES = 7115
EXPECTED_RELATIONSHIPS = 103689

RESULT_FILE = "results/neo4j/neo4j_ingestion.json"


# --------------------------------------------------
# Database reset
# --------------------------------------------------

def clear_database():
    with driver.session() as session:
        session.run("""
            MATCH (n)
            DETACH DELETE n
        """).consume()


# --------------------------------------------------
# Load nodes
# --------------------------------------------------

def load_nodes():
    with open(NODES_FILE, newline="") as file:
        reader = csv.DictReader(file)

        batch = []
        total = 0

        with driver.session() as session:

            for row in reader:

                batch.append({
                    "nodeId": int(row["nodeId"])
                })

                if len(batch) == NODE_BATCH_SIZE:

                    session.run("""
                        UNWIND $rows AS row

                        CREATE (:User {
                            nodeId: row.nodeId
                        })
                    """, rows=batch).consume()

                    total += len(batch)
                    batch.clear()

            # Remaining rows
            if batch:

                session.run("""
                    UNWIND $rows AS row

                    CREATE (:User {
                        nodeId: row.nodeId
                    })
                """, rows=batch).consume()

                total += len(batch)

    return total


# --------------------------------------------------
# Load relationships
# --------------------------------------------------

def load_relationships():
    with open(RELATIONSHIPS_FILE, newline="") as file:
        reader = csv.DictReader(file)

        batch = []
        total = 0

        with driver.session() as session:

            for row in reader:

                batch.append({
                    "fromNodeId": int(row["fromNodeId"]),
                    "toNodeId": int(row["toNodeId"])
                })

                if len(batch) == RELATIONSHIP_BATCH_SIZE:

                    session.run("""
                        UNWIND $rows AS row

                        MATCH (source:User {
                            nodeId: row.fromNodeId
                        })

                        MATCH (target:User {
                            nodeId: row.toNodeId
                        })

                        CREATE (source)-[:VOTED_FOR]->(target)
                    """, rows=batch).consume()

                    total += len(batch)
                    batch.clear()

            # Remaining rows
            if batch:

                session.run("""
                    UNWIND $rows AS row

                    MATCH (source:User {
                        nodeId: row.fromNodeId
                    })

                    MATCH (target:User {
                        nodeId: row.toNodeId
                    })

                    CREATE (source)-[:VOTED_FOR]->(target)
                """, rows=batch).consume()

                total += len(batch)

    return total


# --------------------------------------------------
# Verification
# --------------------------------------------------

def verify_database():

    with driver.session() as session:

        node_result = session.run("""
            MATCH (n:User)
            RETURN count(n) AS count
        """).single()

        relationship_result = session.run("""
            MATCH ()-[r:VOTED_FOR]->()
            RETURN count(r) AS count
        """).single()

        nodes = node_result["count"]
        relationships = relationship_result["count"]

        return nodes, relationships


# --------------------------------------------------
# Save ingestion result
# --------------------------------------------------

def save_result(
    nodes_loaded,
    relationships_loaded,
    ingestion_time,
    nodes,
    relationships
):

    verification_passed = (
        nodes == EXPECTED_NODES
        and relationships == EXPECTED_RELATIONSHIPS
    )

    result = {
        "database": "neo4j",
        "workload": "ingestion",

        "nodes_loaded": nodes_loaded,
        "relationships_loaded": relationships_loaded,

        "ingestion_time_seconds": ingestion_time,

        "nodes_per_second": (
            nodes_loaded / ingestion_time
        ),

        "relationships_per_second": (
            relationships_loaded / ingestion_time
        ),

        "verified_nodes": nodes,
        "verified_relationships": relationships,

        "verification_passed": verification_passed
    }

    with open(RESULT_FILE, "w") as file:
        json.dump(result, file, indent=4)


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    print("Clearing Neo4j...")
    clear_database()

    print("Starting ingestion...")

    start = time.perf_counter()

    nodes_loaded = load_nodes()
    relationships_loaded = load_relationships()

    end = time.perf_counter()

    ingestion_time = end - start

    nodes, relationships = verify_database()

    nodes_per_second = (
        nodes_loaded / ingestion_time
    )

    relationships_per_second = (
        relationships_loaded / ingestion_time
    )

    print("\n========== INGESTION RESULT ==========")

    print(f"Nodes loaded:          {nodes_loaded}")
    print(f"Relationships loaded:  {relationships_loaded}")

    print(
        f"\nIngestion time:        "
        f"{ingestion_time:.4f} seconds"
    )

    print(
        f"Nodes/sec:             "
        f"{nodes_per_second:.2f}"
    )

    print(
        f"Relationships/sec:     "
        f"{relationships_per_second:.2f}"
    )

    print("\n========== DATABASE VERIFICATION ==========")

    print(f"Nodes in database:     {nodes}")
    print(f"Relationships in DB:   {relationships}")

    if (
        nodes == EXPECTED_NODES
        and relationships == EXPECTED_RELATIONSHIPS
    ):
        print("\n✅ Dataset verification PASSED")
    else:
        print("\n❌ Dataset verification FAILED")

    save_result(
        nodes_loaded,
        relationships_loaded,
        ingestion_time,
        nodes,
        relationships
    )

    print(
        f"\nResult saved to:       {RESULT_FILE}"
    )


# --------------------------------------------------
# Entry point
# --------------------------------------------------

if __name__ == "__main__":

    try:
        main()

    finally:
        driver.close()