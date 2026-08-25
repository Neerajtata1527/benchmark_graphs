from databases.memgraph.connection import connection


def main():

    print("\n========== MEMGRAPH INDEXES ==========")

    connection.autocommit = True

    cursor = connection.cursor()

    cursor.execute("""
        SHOW INDEX INFO
    """)

    results = cursor.fetchall()

    for row in results:
        print(row)

    cursor.close()


if __name__ == "__main__":

    try:
        main()

    finally:
        connection.close()