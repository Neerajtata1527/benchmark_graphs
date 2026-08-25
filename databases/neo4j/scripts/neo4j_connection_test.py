
from databases.neo4j.connection import driver
try:
    driver.verify_connectivity()
    print("✅ Successfully connected to neo4j")

finally:
    driver.close() #/