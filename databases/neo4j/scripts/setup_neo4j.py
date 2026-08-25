from databases.neo4j.connection import driver


def create_node_id_index():
    with driver.session() as session:

        print("Creating User.nodeId index...")

        session.run("""
            CREATE INDEX user_node_id_index
            FOR (u:User)
            ON (u.nodeId)
        """).consume()

        print("✅ Index creation request completed")


def show_indexes():
    with driver.session() as session:

        result = session.run("""
            SHOW INDEXES
        """)

        print("\n========== NEO4J INDEXES ==========")

        for record in result:
            print(dict(record))


def main():

    create_node_id_index()
    show_indexes()


if __name__ == "__main__":

    try:
        main()

    finally:
        driver.close()