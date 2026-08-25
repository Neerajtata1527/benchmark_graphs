import json
import random

from databases.cognodb.connection import driver


NUMBER_OF_START_NODES = 100
RANDOM_SEED = 42 #/
OUTPUT_FILE = "data/benchmark_start_nodes.json"


def main():

    random.seed(RANDOM_SEED)

    with driver.session() as session:

        result = session.run("""
            MATCH (u:User)
            RETURN u.nodeId AS nodeId
        """)

        node_ids = [record["nodeId"] for record in result]

    if len(node_ids) < NUMBER_OF_START_NODES: #/
        raise RuntimeError(
            f"Database only contains {len(node_ids)} nodes."
        )

    start_nodes = random.sample(
        node_ids,
        NUMBER_OF_START_NODES
    )

    with open(OUTPUT_FILE, "w") as file:
        json.dump(start_nodes, file, indent=4)

    print(f"Generated {len(start_nodes)} benchmark start nodes.")
    print(f"Random seed: {RANDOM_SEED}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    try:
        main()
    finally:
        driver.close()