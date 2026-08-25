from databases.arangodb.connection import db


COLLECTION = "users"
INDEX_NAME = "user_node_id_index"


def main():

    collection = db.collection(COLLECTION)

    indexes = collection.indexes()

    print("\n========== ARANGODB INDEXES ==========")

    found = False

    for index in indexes:

        print(index)

        if index.get("name") == INDEX_NAME:
            found = True

    if found:

        print(
            f"\n✅ {INDEX_NAME} verified."
        )

    else:

        print(
            f"\n❌ {INDEX_NAME} not found."
        )


if __name__ == "__main__":

    main()