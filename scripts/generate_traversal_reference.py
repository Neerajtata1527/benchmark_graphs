import json

from databases.cognodb.connection import driver


START_NODES_FILE = "data/benchmark/benchmark_start_nodes.json"
OUTPUT_FILE = "data/benchmark/traversal_reference.json"


TRAVERSAL_QUERIES = {
    1: """
        MATCH (u:User {nodeId: $start_id})
              -[:VOTED_FOR]->
              (v)
        RETURN DISTINCT v.nodeId AS nodeId
    """,

    2: """
        MATCH (u:User {nodeId: $start_id})
              -[:VOTED_FOR]->
              ()
              -[:VOTED_FOR]->
              (v)
        RETURN DISTINCT v.nodeId AS nodeId
    """,

    3: """
        MATCH (u:User {nodeId: $start_id})
              -[:VOTED_FOR]->
              ()
              -[:VOTED_FOR]->
              ()
              -[:VOTED_FOR]->
              (v)
        RETURN DISTINCT v.nodeId AS nodeId
    """
}


def load_start_nodes():
    with open(START_NODES_FILE) as file:
        return json.load(file)


def get_results(session, query, start_id):
    result = session.run(
        query,
        start_id=start_id
    )

    return sorted(
        record["nodeId"]
        for record in result
    ) #/


def main():

    start_nodes = load_start_nodes()

    reference = {}

    with driver.session() as session:

        for hop, query in TRAVERSAL_QUERIES.items():

            print(f"Generating {hop}-hop reference...")

            reference[str(hop)] = {}

            for start_id in start_nodes:

                node_ids = get_results(
                    session,
                    query,
                    start_id
                )

                reference[str(hop)][str(start_id)] = node_ids

    with open(OUTPUT_FILE, "w") as file:

        json.dump(
            reference,
            file,
            indent=4
        )

    print(
        f"\n✅ Traversal reference saved to {OUTPUT_FILE}"
    )


if __name__ == "__main__":

    try:
        main()

    finally:
        driver.close()