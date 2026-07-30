from datetime import datetime, timezone
from sqlalchemy.orm import Session
from database.connection import engine
from database.models import Platform, User, Problem, Submission, Tag
from connectors.leetcode_connector import (
    get_full_submission_history,
    get_recent_accepted_submissions,
    get_problem_details,
    get_authenticated_username,
    username_exists,
)


def _get_or_create_user(session, username, platform):
    user = session.query(User).filter_by(username=username, platform_id=platform.id).first()
    if not user:
        user = User(username=username, platform_id=platform.id)
        session.add(user)
        session.commit()
        print(f"Created new user: {user}")
    else:
        print(f"Found existing user: {user}")
    return user


def _save_submissions(session, user, platform, submissions):
    added_count = 0
    skipped_count = 0

    for i, sub in enumerate(submissions, 1):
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
            print(f"  \u26a0\ufe0f Error on '{sub.get('title')}': {e}. Rolling back and continuing...")
            session.rollback()
            skipped_count += 1
            continue

        if i % 25 == 0:
            print(f"  Progress: {i}/{len(submissions)} processed...")

    return added_count, skipped_count


def sync_user(username: str, max_pages: int = 150, session_cookie: str = None, csrf_token: str = None):
    with Session(engine) as session:
        platform = session.query(Platform).filter_by(name="LeetCode").first()
        if not platform:
            raise Exception("LeetCode platform not seeded. Run database.seed first.")

        if not username_exists(username):
            raise ValueError(f"LeetCode username '{username}' does not exist or is not accessible. Please check spelling.")

        user = _get_or_create_user(session, username, platform)

        already_synced_titles = {
            p.title for p in
            session.query(Problem).join(Submission).filter(Submission.user_id == user.id).all()
        }
        print(f"Already synced: {len(already_synced_titles)} problems for this user.")

        authenticated_username = get_authenticated_username(session_cookie, csrf_token)
        is_authenticated_for_this_user = (
            authenticated_username and authenticated_username.lower() == username.lower()
        )
        do_full_sync = is_authenticated_for_this_user and len(already_synced_titles) < 50

        if do_full_sync:
            print(f"✅ Authenticated as '{authenticated_username}' - running FULL history sync.")
            raw_submissions = get_full_submission_history(max_pages, session_cookie, csrf_token)
            print(f"Fetched {len(raw_submissions)} raw accepted submissions.")
            earliest_by_title = {}
            for sub in raw_submissions:
                title = sub["title"]
                ts = int(sub["timestamp"])
                if title not in earliest_by_title or ts < int(earliest_by_title[title]["timestamp"]):
                    earliest_by_title[title] = sub
            all_submissions = list(earliest_by_title.values())
            print(f"Deduplicated to {len(all_submissions)} unique solved problems.")
        elif is_authenticated_for_this_user:
            print(f"✅ Authenticated as '{authenticated_username}' - quick sync (recent activity only).")
            all_submissions = get_recent_accepted_submissions(username, limit=20)
        else:
            if authenticated_username:
                print(f"⚠️ Cookies belong to '{authenticated_username}', not '{username}'. Using PUBLIC sync.")
            else:
                print("⚠️ No session cookies provided. Using PUBLIC sync (limited to ~20 recent submissions).")
            all_submissions = get_recent_accepted_submissions(username, limit=20)

        new_submissions = [s for s in all_submissions if s["title"] not in already_synced_titles]
        print(f"New problems to sync: {len(new_submissions)} (skipping {len(all_submissions) - len(new_submissions)} already synced).")

        if not new_submissions:
            print("\n✅ Nothing new to sync. Already up to date.")
            return

        added_count, skipped_count = _save_submissions(session, user, platform, new_submissions)
        print(f"\n✅ Sync complete. New problems added: {added_count} | Skipped (errors): {skipped_count}")
if __name__ == "__main__":
    username = input("Enter LeetCode username to sync: ")
    try:
        sync_user(username)
    except ValueError as e:
        print(f"\n❌ {e}")
    except Exception as e:
        print(f"\n❌ Unexpected error during sync: {e}")