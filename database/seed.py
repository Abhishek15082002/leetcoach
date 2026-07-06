from database.connection import engine
from database.models import Platform
from sqlalchemy.orm import Session

def seed_platforms():
    with Session(engine) as session:
        existing = session.query(Platform).filter_by(name="LeetCode").first()
        if existing:
            print("LeetCode platform already exists, skipping.")
            return

        leetcode = Platform(name="LeetCode", base_url="https://leetcode.com")
        session.add(leetcode)
        session.commit()
        print(f"✅ Seeded platform: {leetcode}")

if __name__ == "__main__":
    seed_platforms()