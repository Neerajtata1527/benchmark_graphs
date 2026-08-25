import os

import mgclient

from dotenv import load_dotenv


load_dotenv()


HOST = os.getenv("MEMGRAPH_HOST")

PORT = os.getenv("MEMGRAPH_PORT")

USERNAME = os.getenv("MEMGRAPH_USERNAME")

PASSWORD = os.getenv("MEMGRAPH_PASSWORD")


if not HOST:
    raise ValueError("MEMGRAPH_HOST is not set")

if not PORT:
    raise ValueError("MEMGRAPH_PORT is not set")

if not USERNAME:
    raise ValueError("MEMGRAPH_USERNAME is not set")

if not PASSWORD:
    raise ValueError("MEMGRAPH_PASSWORD is not set")


connection = mgclient.connect(
    host=HOST,
    port=int(PORT),
    username=USERNAME,
    password=PASSWORD,
    sslmode=mgclient.MG_SSLMODE_REQUIRE
)

print("✅ Memgraph connection successful.")