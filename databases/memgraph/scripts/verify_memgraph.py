from databases.memgraph.connection import connection


EXPECTED_NODES = 7115
EXPECTED_RELATIONSHIPS = 103689


def main():

    connection.autocommit = True

    cursor = connection.cursor()

    cursor.execute("""
        MATCH (n)
        RETURN count(n) AS count
    """)

    nodes = cursor.fetchone()[0]

    cursor.execute("""
        MATCH ()-[r]->()
        RETURN count(r) AS count
    """)

    relationships = cursor.fetchone()[0]

    cursor.close()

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
        connection.close()