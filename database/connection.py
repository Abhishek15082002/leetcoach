import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Load variables from .env into the environment
load_dotenv()

# Read the DATABASE_URL we just set
DATABASE_URL = os.getenv("DATABASE_URL")
# print("DEBUG - DATABASE_URL is:", repr(DATABASE_URL)) 
# Create an "engine" - this is SQLAlchemy's core object that manages
# the connection pool to your database. It doesn't connect immediately;
# it connects lazily when you actually run a query.
engine = create_engine(DATABASE_URL)

def test_connection():
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT version();"))
            version = result.fetchone()
            print("Connected successfully!")
            print("PostgreSQL version:", version[0])
    except Exception as e:
        print("Connection failed:")
        print(e)

if __name__ == "__main__":
    test_connection()