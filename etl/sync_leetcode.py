from datetime import datetime, timezone
from sqlalchemy.orm import Session
from database.connection import engine
from database.models import Platform, User, Problem, Submission, Tag
from connectors.leetcode_connector import get_recent_accepted_submissions, get_problem_details


def sync_user(username: str):
    with Session(engine) as session:
        platform = session.query(Platform).filter_by(name="LeetCode").first()
        if not platform:
            raise Exception("LeetCode platform not seeded. Run database.seed first.")

        # Get or create the user
        user = session.query(User).filter_by(username=username, platform_id=platform.id).first()
        if not user:
            user = User(username=username, platform_id=platform.id)
            session.add(user)
            session.commit()
            print(f"Created new user: {user}")
        else:
            print(f"Found existing user: {user}")

        # Fetch recent accepted submissions
        submissions = get_recent_accepted_submissions(username, limit=20)
        print(f"Fetched {len(submissions)} recent accepted submissions.")

        for sub in submissions:
            title_slug = sub["titleSlug"]

            # Get or create the problem
            problem = session.query(Problem).filter_by(title=sub["title"], platform_id=platform.id).first()
            if not problem:
                details = get_problem_details(title_slug)

                problem = Problem(
                    platform_id=platform.id,
                    title=details["title"],
                    difficulty=details["difficulty"],
                    url=f"https://leetcode.com/problems/{title_slug}/"
                )
                session.add(problem)

                # Handle multiple tags properly
                for tag_info in details["topicTags"]:
                    tag_name = tag_info["name"]
                    tag = session.query(Tag).filter_by(name=tag_name).first()
                    if not tag:
                        tag = Tag(name=tag_name)
                        session.add(tag)
                        session.commit()
                    problem.tags.append(tag)

                session.commit()
                
                print(f"  Added problem: {problem} with tags: {[t.name for t in problem.tags]}")

            # Check if this submission already exists (avoid duplicates)
            submitted_at = datetime.fromtimestamp(int(sub["timestamp"]), tz=timezone.utc)
            existing_submission = session.query(Submission).filter_by(
                user_id=user.id, problem_id=problem.id, submitted_at=submitted_at
            ).first()

            if not existing_submission:
                submission = Submission(
                    user_id=user.id,
                    problem_id=problem.id,
                    status="Accepted",
                    submitted_at=submitted_at
                )
                session.add(submission)
                session.commit()
                print(f"  Logged submission for: {problem.title}")

        print("✅ Sync complete.")


if __name__ == "__main__":
    username = input("Enter LeetCode username to sync: ")
    sync_user(username)