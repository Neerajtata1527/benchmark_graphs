from databases.arangodb.connection import db


EXPECTED_NODES = 7115
EXPECTED_RELATIONSHIPS = 103689


def main():

    print("========== ARANGODB FINAL VERIFICATION ==========")

    node_cursor = db.aql.execute(
        """
        RETURN LENGTH(
            FOR u IN users
                RETURN 1
        )
        """
    )

    node_count = next(node_cursor)

    relationship_cursor = db.aql.execute(
        """
        RETURN LENGTH(
            FOR e IN voted_for
                RETURN 1
        )
        """
    )

    relationship_count = next(
        relationship_cursor
    )

    print(
        f"Expected nodes:          {EXPECTED_NODES}"
    )

    print(
        f"Nodes in database:       {node_count}"
    )

    print()

    print(
        f"Expected relationships:  "
        f"{EXPECTED_RELATIONSHIPS}"
    )

    print(
        f"Relationships in DB:     "
        f"{relationship_count}"
    )

    if (
        node_count == EXPECTED_NODES
        and relationship_count == EXPECTED_RELATIONSHIPS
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