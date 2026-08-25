import csv
import time

from databases.arangodb.connection import db


NODES_FILE = "data/wiki_vote/nodes.csv"
RELATIONSHIPS_FILE = "data/wiki_vote/relationships.csv"

NODE_BATCH_SIZE = 500
RELATIONSHIP_BATCH_SIZE = 1000

VERTEX_COLLECTION = "users"
EDGE_COLLECTION = "voted_for"


# --------------------------------------------------
# Database setup
# --------------------------------------------------

def setup_collections():

    if not db.has_collection(VERTEX_COLLECTION):

        db.create_collection(
            VERTEX_COLLECTION
        )

    if not db.has_collection(EDGE_COLLECTION):

        db.create_collection(
            EDGE_COLLECTION,
            edge=True
        )


# --------------------------------------------------
# Clear database
# --------------------------------------------------

def clear_database():

    if db.has_collection(VERTEX_COLLECTION):

        db.collection(
            VERTEX_COLLECTION
        ).truncate()

    if db.has_collection(EDGE_COLLECTION):

        db.collection(
            EDGE_COLLECTION
        ).truncate()


# --------------------------------------------------
# Load nodes
# --------------------------------------------------

def load_nodes():

    collection = db.collection(
        VERTEX_COLLECTION
    )

    total = 0
    batch = []

    with open(
        NODES_FILE,
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            node_id = int(
                row["nodeId"]
            )

            batch.append({
                "_key": str(node_id),
                "nodeId": node_id
            })

            if len(batch) == NODE_BATCH_SIZE:

                collection.insert_many(
                    batch,
                    overwrite=True
                )

                total += len(batch)
                batch.clear()

        if batch:

            collection.insert_many(
                batch,
                overwrite=True
            )

            total += len(batch)

    return total


# --------------------------------------------------
# Load relationships
# --------------------------------------------------

def load_relationships():

    collection = db.collection(
        EDGE_COLLECTION
    )

    total = 0
    batch = []

    with open(
        RELATIONSHIPS_FILE,
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for index, row in enumerate(reader):

            from_node = int(
                row["fromNodeId"]
            )

            to_node = int(
                row["toNodeId"]
            )

            batch.append({
                "_key": f"{from_node}_{to_node}_{index}",
                "_from": (
                    f"{VERTEX_COLLECTION}/{from_node}"
                ),
                "_to": (
                    f"{VERTEX_COLLECTION}/{to_node}"
                ),
                "fromNodeId": from_node,
                "toNodeId": to_node
            })

            if len(batch) == RELATIONSHIP_BATCH_SIZE:

                collection.insert_many(
                    batch,
                    overwrite=True
                )

                total += len(batch)
                batch.clear()

        if batch:

            collection.insert_many(
                batch,
                overwrite=True
            )

            total += len(batch)

    return total


# --------------------------------------------------
# Verification
# --------------------------------------------------

def verify_database():

    node_count = db.collection(
        VERTEX_COLLECTION
    ).count()

    relationship_count = db.collection(
        EDGE_COLLECTION
    ).count()

    return (
        node_count,
        relationship_count
    )


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    print(
        "========== ARANGODB INGESTION =========="
    )

    print(
        "Setting up collections..."
    )

    setup_collections()

    print(
        "Clearing existing data..."
    )

    clear_database()

    print(
        "Starting ingestion..."
    )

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

    nodes, relationships = (
        verify_database()
    )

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

    main()