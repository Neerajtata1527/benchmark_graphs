import os

from arango import ArangoClient
from dotenv import load_dotenv


load_dotenv()


HOST = os.getenv("ARANGODB_HOST", "localhost")
PORT = int(os.getenv("ARANGODB_PORT", "8529"))
USERNAME = os.getenv("ARANGODB_USERNAME")
PASSWORD = os.getenv("ARANGODB_PASSWORD")
DATABASE = os.getenv("ARANGODB_DATABASE", "benchmark")


if not USERNAME:
    raise ValueError("ARANGODB_USERNAME is not set")

if not PASSWORD:
    raise ValueError("ARANGODB_PASSWORD is not set")


URL = f"http://{HOST}:{PORT}"


client = ArangoClient(hosts=URL)

db = client.db(
    DATABASE,
    username=USERNAME,
    password=PASSWORD,
)