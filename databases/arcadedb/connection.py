import os

from dotenv import load_dotenv
from neo4j import GraphDatabase


load_dotenv()


URI = os.getenv(
    "ARCADEDB_URI",
    "bolt://localhost:7687"
)

USERNAME = os.getenv(
    "ARCADEDB_USERNAME",
    "root"
)

PASSWORD = os.getenv(
    "ARCADEDB_PASSWORD",
    "arcadepass"
)

DATABASE = os.getenv(
    "ARCADEDB_DATABASE",
    "benchmark"
)


driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)