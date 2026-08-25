import json

from databases.cognodb.connection import driver


START_NODES_FILE = "data/benchmark_start_nodes.json"
OUTPUT_FILE = "data/aggregation_reference.json"


AGGREGATION_QUERY = """
    MATCH (u:User {nodeId: $start_id})
          -[:VOTED_FOR]->
          (v)
    RETURN count(v) AS vote_count
"""


def main():

    with open(START_NODES_FILE) as file:
        start_nodes = json.load(file)

    reference = {}

    with driver.session() as session:

        for start_id in start_nodes:

            result = session.run(
                AGGREGATION_QUERY,
                start_id=start_id
            )

            record = result.single()

            reference[str(start_id)] = record["vote_count"]

    with open(OUTPUT_FILE, "w") as file:

        json.dump(
            reference,
            file,
            indent=4
        )

    print(
        f"✅ Aggregation reference saved to {OUTPUT_FILE}"
    )


if __name__ == "__main__":

    try:
        main()

    finally:
        driver.close()