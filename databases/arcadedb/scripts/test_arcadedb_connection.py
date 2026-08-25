from databases.arcadedb.connection import (
    driver,
    DATABASE
)


def main():

    with driver.session(
        database=DATABASE
    ) as session:

        result = session.run(
            "RETURN 1 AS test"
        )

        value = result.single()["test"]

        print("✅ ArcadeDB connection successful.")
        print(f"Result: ({value},)")


if __name__ == "__main__":

    try:
        main()

    finally:
        driver.close()