from databases.memgraph.connection import connection


def main():

    print("Creating User.nodeId index...")

    connection.autocommit = True

    cursor = connection.cursor()

    cursor.execute("""
        CREATE INDEX ON :User(nodeId)
    """)

    cursor.close()

    print("✅ Index creation request completed.")


if __name__ == "__main__":

    try:
        main()

    finally:
        connection.close()