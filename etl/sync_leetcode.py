from datetime import datetime, timezone
from sqlalchemy.orm import Session
from database.connection import engine
from database.models import Platform, User, Problem, Submission, Tag
from connectors.leetcode_connector import get_full_submission_history, get_problem_details


def sync_user_full_history(username: str, max_pages: int = 150):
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

        # Fetch full accepted submission history (authenticated, deduped by title below)
        raw_submissions = get_full_submission_history(max_pages=max_pages)
        print(f"Fetched {len(raw_submissions)} raw accepted submissions (includes resubmissions).")

        # Deduplicate: keep only the EARLIEST accepted timestamp per unique problem title
        earliest_by_title = {}
        for sub in raw_submissions:
            title = sub["title"]
            ts = int(sub["timestamp"])
            if title not in earliest_by_title or ts < int(earliest_by_title[title]["timestamp"]):
                earliest_by_title[title] = sub

        unique_submissions = list(earliest_by_title.values())
        print(f"Deduplicated to {len(unique_submissions)} unique solved problems.")

        added_count = 0
        skipped_count = 0

        for i, sub in enumerate(unique_submissions, 1):
            try:
                title_slug = sub["titleSlug"]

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

                    for tag_info in details["topicTags"]:
                        tag_name = tag_info["name"]
                        tag = session.query(Tag).filter_by(name=tag_name).first()
                        if not tag:
                            tag = Tag(name=tag_name)
                            session.add(tag)
                            session.commit()
                        problem.tags.append(tag)

                    session.commit()
                    added_count += 1

                submitted_at = datetime.fromtimestamp(int(sub["timestamp"]), tz=timezone.utc)
                existing_submission = session.query(Submission).filter_by(
                    user_id=user.id, problem_id=problem.id, submitted_at=submitted_at
                ).first()

                if not existing_submission:
                    submission = Submission(
                        user_id=user.id,
                        problem_id=problem.id,
                        status="Accepted",
                        language=sub.get("lang"),
                        submitted_at=submitted_at
                    )
                    session.add(submission)
                    session.commit()

            except Exception as e:
                print(f"  ⚠️ Error on '{sub['title']}': {e}. Rolling back and continuing...")
                session.rollback()
                skipped_count += 1
                continue

            if i % 25 == 0:
                print(f"  Progress: {i}/{len(unique_submissions)} processed...")
        print(f"\n✅ Sync complete. New problems added: {added_count} | Skipped (fetch errors): {skipped_count}")


if __name__ == "__main__":
    username = input("Enter LeetCode username to sync (must match your authenticated session): ")
    sync_user_full_history(username, max_pages=150)