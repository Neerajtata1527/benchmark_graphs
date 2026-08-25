from databases.arcadedb.connection import driver, DATABASE

import csv
import time


NODES_FILE = "data/wiki_vote/nodes.csv"
RELATIONSHIPS_FILE = "data/wiki_vote/relationships.csv"

NODE_BATCH_SIZE = 500
RELATIONSHIP_BATCH_SIZE = 1000


# --------------------------------------------------
# Database reset
# --------------------------------------------------

def clear_database():

    with driver.session(database=DATABASE) as session:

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

        with driver.session(
            database=DATABASE
        ) as session:

            for row in reader:

                batch.append({
                    "nodeId": int(row["nodeId"])
                })

                if len(batch) == NODE_BATCH_SIZE:

                    session.run(
                        """
                        UNWIND $rows AS row

                        CREATE (:User {
                            nodeId: row.nodeId
                        })
                        """,
                        rows=batch
                    ).consume()

                    total += len(batch)
                    batch.clear()

            if batch:

                session.run(
                    """
                    UNWIND $rows AS row

                    CREATE (:User {
                        nodeId: row.nodeId
                    })
                    """,
                    rows=batch
                ).consume()

                total += len(batch)

    return total


# --------------------------------------------------
# Load relationships
# --------------------------------------------------

def load_relationships():

    with open(
        RELATIONSHIPS_FILE,
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        batch = []
        total = 0

        with driver.session(
            database=DATABASE
        ) as session:

            for row in reader:

                batch.append({
                    "fromNodeId": int(
                        row["fromNodeId"]
                    ),
                    "toNodeId": int(
                        row["toNodeId"]
                    )
                })

                if len(batch) == RELATIONSHIP_BATCH_SIZE:

                    session.run(
                        """
                        UNWIND $rows AS row

                        MATCH (
                            source:User {
                                nodeId: row.fromNodeId
                            }
                        )

                        MATCH (
                            target:User {
                                nodeId: row.toNodeId
                            }
                        )

                        CREATE (
                            source
                        )-[:VOTED_FOR]->(
                            target
                        )
                        """,
                        rows=batch
                    ).consume()

                    total += len(batch)
                    batch.clear()

            if batch:

                session.run(
                    """
                    UNWIND $rows AS row

                    MATCH (
                        source:User {
                            nodeId: row.fromNodeId
                        }
                    )

                    MATCH (
                        target:User {
                            nodeId: row.toNodeId
                        }
                    )

                    CREATE (
                        source
                    )-[:VOTED_FOR]->(
                        target
                    )
                    """,
                    rows=batch
                ).consume()

                total += len(batch)

    return total


# --------------------------------------------------
# Verification
# --------------------------------------------------

def verify_database():

    with driver.session(
        database=DATABASE
    ) as session:

        node_result = session.run(
            """
            MATCH (n:User)
            RETURN count(n) AS count
            """
        ).single()

        relationship_result = session.run(
            """
            MATCH ()-[r:VOTED_FOR]->()
            RETURN count(r) AS count
            """
        ).single()

        nodes = node_result["count"]
        relationships = relationship_result["count"]

        return nodes, relationships


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    print("Clearing ArcadeDB...")

    clear_database()

    print("Starting ingestion...")

    start = time.perf_counter()

    nodes_loaded = load_nodes()

    print(
        f"Nodes loaded: {nodes_loaded}"
    )

    relationships_loaded = load_relationships()

    print(
        f"Relationships loaded: "
        f"{relationships_loaded}"
    )

    end = time.perf_counter()

    ingestion_time = end - start

    nodes, relationships = verify_database()

    print(
        "\n========== INGESTION RESULT =========="
    )

    print(
        f"Nodes loaded:          {nodes_loaded}"
    )

    print(
        f"Relationships loaded:  "
        f"{relationships_loaded}"
    )

    print(
        f"\nIngestion time:        "
        f"{ingestion_time:.4f} seconds"
    )

    print(
        f"Nodes/sec:             "
        f"{nodes_loaded / ingestion_time:.2f}"
    )

    print(
        f"Relationships/sec:     "
        f"{relationships_loaded / ingestion_time:.2f}"
    )

    print(
        "\n========== DATABASE VERIFICATION =========="
    )

    print(
        f"Nodes in database:     {nodes}"
    )

    print(
        f"Relationships in DB:   "
        f"{relationships}"
    )

    if (
        nodes == 7115
        and relationships == 103689
    ):

        print(
            "\n✅ Dataset verification PASSED"
        )

    else:

        print(
            "\n❌ Dataset verification FAILED"
        )


if __name__ == "__main__":

    try:
        main()

    finally:
        driver.close()