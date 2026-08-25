from databases.cognodb.connection import driver


EXPECTED_NODES = 7115
EXPECTED_RELATIONSHIPS = 103689


def main():

    with driver.session() as session:

        node_result = session.run(
            "MATCH (n) RETURN count(n) AS count"
        )

        relationship_result = session.run(
            "MATCH ()-[r]->() RETURN count(r) AS count"
        )

        nodes = node_result.single()["count"] #/
        relationships = relationship_result.single()["count"] #/

    print("\n========== DATABASE VERIFICATION ==========")

    print(f"Expected nodes:          {EXPECTED_NODES}")
    print(f"Nodes in database:       {nodes}")

    print(f"\nExpected relationships:  {EXPECTED_RELATIONSHIPS}")
    print(f"Relationships in DB:     {relationships}")

    if (
        nodes == EXPECTED_NODES
        and relationships == EXPECTED_RELATIONSHIPS
    ):
        print("\n✅ Dataset verification PASSED")

    else:
        print("\n❌ Dataset verification FAILED")


if __name__ == "__main__":

    try:
        main()

    finally:
        driver.close()