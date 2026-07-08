from database.base import Base
from database.connection import engine
from database.models import Platform, User, Problem, Submission, Tag, problem_tags

def reset_all_tables():
    Base.metadata.drop_all(engine)
    print("🗑️  Dropped all tables.")
    Base.metadata.create_all(engine)
    print("✅ Recreated all tables.")

if __name__ == "__main__":
    confirm = input("This will DELETE all data. Type 'yes' to continue: ")
    if confirm.lower() == "yes":
        reset_all_tables()
    else:
        print("Cancelled.")