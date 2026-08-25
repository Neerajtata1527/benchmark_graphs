from databases.arcadedb.connection import driver, DATABASE


def main():

    print("========== ARCADEDB INDEX SETUP ==========")

    with driver.session(database=DATABASE) as session:

        result = session.run(
            """
            CREATE INDEX `User[nodeId]` IF NOT EXISTS
            ON User (nodeId)
            """
        )

        result.consume()

    print("✅ User.nodeId index creation completed.")


if __name__ == "__main__":

    try:
        main()

    finally:
        driver.close()