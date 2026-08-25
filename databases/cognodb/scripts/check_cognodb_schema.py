from databases.cognodb.connection import driver


def main():

    with driver.session() as session:

        result = session.run("SHOW INDEXES")

        for record in result:
            print(record.data())


if __name__ == "__main__":
    try:
        main()
    finally:
        driver.close()