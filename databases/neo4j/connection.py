import os

from dotenv import load_dotenv
from neo4j import GraphDatabase


load_dotenv()


URI = os.getenv("NEO4J_URI")
USERNAME = os.getenv("NEO4J_USERNAME")
PASSWORD = os.getenv("NEO4J_PASSWORD")


if not URI:
    raise ValueError("NEO4J_URI is not set")

if not USERNAME:
    raise ValueError("NEO4J_USERNAME is not set")

if not PASSWORD:
    raise ValueError("NEO4J_PASSWORD is not set")


driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)