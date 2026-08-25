from databases.arangodb.connection import db


def main():

    result = db.version()

    print("✅ ArangoDB connection successful.")
    print(f"Version: {result}")


if __name__ == "__main__":
    main()