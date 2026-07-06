from database.base import Base
from database.connection import engine
from database.models import Platform, User, Problem, Submission

def create_all_tables():
    Base.metadata.create_all(engine)
    print("All tables created successfully.")

if __name__ == "__main__":
    create_all_tables()