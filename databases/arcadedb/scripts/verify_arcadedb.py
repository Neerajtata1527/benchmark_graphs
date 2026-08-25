from databases.arcadedb.connection import driver, DATABASE


EXPECTED_NODES = 7115
EXPECTED_RELATIONSHIPS = 103689


def main():

    print("========== ARCADEDB FINAL VERIFICATION ==========")

    with driver.session(database=DATABASE) as session:

        node_result = session.run(
            """
            MATCH (u:User)
            RETURN count(u) AS total
            """
        )

        node_count = node_result.single()["total"]

        relationship_result = session.run(
            """
            MATCH ()-[r:VOTED_FOR]->()
            RETURN count(r) AS total
            """
        )

        relationship_count = (
            relationship_result.single()["total"]
        )

    print(
        f"Expected nodes:          {EXPECTED_NODES}"
    )

    print(
        f"Nodes in database:       {node_count}"
    )

    print()

    print(
        f"Expected relationships:  {EXPECTED_RELATIONSHIPS}"
    )

    print(
        f"Relationships in DB:     {relationship_count}"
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

    try:
        main()

    finally:
        driver.close()