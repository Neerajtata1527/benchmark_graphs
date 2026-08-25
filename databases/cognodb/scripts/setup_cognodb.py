from databases.cognodb.connection import driver


def main():
    try:
        with driver.session() as session: #/

            print("Creating User.nodeId index...")

            session.run("""
                CREATE INDEX user_node_id_index IF NOT EXISTS
                FOR (u:User)
                ON (u.nodeId)
            """).consume() #/

            print("✅ Index creation request completed")

    finally:
        driver.close()


if __name__ == "__main__":
    main()