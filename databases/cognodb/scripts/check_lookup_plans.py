from databases.cognodb.connection import driver


QUERIES = {
    "point_lookup": """
        EXPLAIN
        MATCH (u:User)
        WHERE u.nodeId = $node_id
        RETURN u.nodeId
    """,

    "indexed_lookup": """
        EXPLAIN
        MATCH (u:User {nodeId: $node_id})
        RETURN u.nodeId
    """
}


def print_plan(plan, level=0):

    if plan is None:
        return

    indent = "  " * level

    # CognoDB is returning the plan as a dictionary.
    if isinstance(plan, dict):

        print(f"{indent}Plan node:")

        for key, value in plan.items():

            # Don't recursively print children here.
            if key == "children":
                continue

            print(
                f"{indent}  {key}: {value}"
            )

        children = plan.get("children", [])

        for child in children:
            print_plan(
                child,
                level + 1
            )

    else:
        print(
            f"{indent}{plan}"
        )


def main():

    with driver.session() as session:

        for name, query in QUERIES.items():

            print(
                f"\n========== {name.upper()} =========="
            )

            result = session.run(
                query,
                node_id=5931
            )

            summary = result.consume()

            print("\nQuery plan:")

            print_plan(summary.plan)


if __name__ == "__main__":

    try:
        main()

    finally:
        driver.close()