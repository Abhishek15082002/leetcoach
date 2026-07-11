import pandas as pd
from sqlalchemy.orm import Session
from database.connection import engine
from database.models import User, Problem, Submission
from connectors.leetcode_connector import get_problems_by_topic, get_tag_problem_counts, get_problem_details
from ml.features import build_feature_row, encode_difficulty


def get_user_avg_difficulty(session, user_id):
    submissions = session.query(Submission).filter_by(user_id=user_id).all()
    if not submissions:
        return 1.0
    diffs = []
    for sub in submissions:
        problem = session.query(Problem).filter_by(id=sub.problem_id).first()
        if problem and problem.difficulty:
            diffs.append(encode_difficulty(problem.difficulty))
    return sum(diffs) / len(diffs) if diffs else 1.0


def build_training_data(username: str):
    with Session(engine) as session:
        user = session.query(User).filter_by(username=username).first()
        if not user:
            raise Exception(f"User '{username}' not found. Sync first.")

        solved_problems = session.query(Problem).join(Submission).filter(Submission.user_id == user.id).all()
        solved_titles = {p.title for p in solved_problems}
        solved_topics = set()
        for p in solved_problems:
            for tag in p.tags:
                solved_topics.add(tag.name)

        tag_counts = get_tag_problem_counts(username)
        user_avg_difficulty = get_user_avg_difficulty(session, user.id)

        rows = []

        # Positive examples: problems you've actually solved (from synced data)
        for p in solved_problems:
            if not p.tags:
                continue
            topic_count = max((tag_counts.get(t.name, 0) for t in p.tags), default=0)

            # Fetch REAL acceptance rate to avoid data leakage from a fake constant value
            title_slug = p.url.rstrip("/").split("/")[-1] if p.url else None
            acceptance_rate = 50.0  # fallback only if lookup fails
            if title_slug:
                try:
                    details = get_problem_details(title_slug)
                    acceptance_rate = details.get("acRate", 50.0)
                except Exception as e:
                    print(f"Failed to fetch acRate for '{title_slug}': {e}")
                # title_slug = p.url.rstrip("/").split("/")[-1] if p.url else None
                # print(f"DEBUG: problem='{p.title}' url='{p.url}' slug='{title_slug}'")

            row = build_feature_row(p.difficulty, acceptance_rate, topic_count, user_avg_difficulty)
            row["label"] = 1
            rows.append(row)

        # Negative examples: fetch candidates from topics you've touched, exclude solved titles
        topics_to_sample = list(solved_topics) if solved_topics else ["Array", "Graph"]
        for topic in topics_to_sample:
            try:
                candidates = get_problems_by_topic(topic.lower().replace(" ", "-"), limit=15)
            except Exception:
                continue
            topic_count = tag_counts.get(topic, 0)
            for c in candidates:
                if c["title"] in solved_titles:
                    continue
                row = build_feature_row(c["difficulty"], c["acRate"], topic_count, user_avg_difficulty)
                row["label"] = 0
                rows.append(row)

        df = pd.DataFrame(rows)
        return df


if __name__ == "__main__":
    username = input("Enter username to build training data for: ")
    df = build_training_data(username)
    print(df.head(10))
    print(f"\nTotal rows: {len(df)} | Positives: {df['label'].sum()} | Negatives: {(df['label']==0).sum()}")
    df.to_csv("ml/training_data.csv", index=False)
    print("Saved to ml/training_data.csv")