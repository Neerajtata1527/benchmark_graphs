from databases.arangodb.connection import db


COLLECTION = "users"
INDEX_FIELDS = ["nodeId"]
INDEX_NAME = "user_node_id_index"


def main():

    collection = db.collection(COLLECTION)

    print("========== ARANGODB INDEX SETUP ==========")

    existing_indexes = collection.indexes()

    for index in existing_indexes:

        if index.get("name") == INDEX_NAME:

            print(
                f"✅ Index already exists: {INDEX_NAME}"
            )

            return

    print(
        f"Creating index on {COLLECTION}.nodeId..."
    )

    collection.add_persistent_index(
        fields=INDEX_FIELDS,
        name=INDEX_NAME
    )

    print(
        f"✅ Index created: {INDEX_NAME}"
    )


if __name__ == "__main__":

    main()