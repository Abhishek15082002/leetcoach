import joblib
import pandas as pd
from sqlalchemy.orm import Session
from database.connection import engine
from database.models import User, Problem, Submission
from connectors.leetcode_connector import get_problems_by_topic, get_tag_problem_counts, get_problem_details
from ml.features import build_feature_row, encode_difficulty, FEATURE_COLUMNS
from ml.build_training_data import get_user_avg_difficulty

MODEL_PATH = "ml/recommendation_model.joblib"


def recommend_problems(username: str, topic: str, top_n: int = 5):
    model = joblib.load(MODEL_PATH)

    with Session(engine) as session:
        user = session.query(User).filter_by(username=username).first()
        if not user:
            raise Exception(f"User '{username}' not found. Sync first.")

        # Problems we know the user has solved (from our synced data)
        solved_problems = session.query(Problem).join(Submission).filter(Submission.user_id == user.id).all()
        solved_titles = {p.title for p in solved_problems}

        tag_counts = get_tag_problem_counts(username)
        topic_count = tag_counts.get(topic, 0)
        user_avg_difficulty = get_user_avg_difficulty(session, user.id)

        from connectors.leetcode_connector import resolve_topic_slug
        topic_slug = resolve_topic_slug(topic)
        candidates = get_problems_by_topic(topic_slug, limit=30)

        scored = []
        for c in candidates:
            if c["title"] in solved_titles:
                continue

            row = build_feature_row(
                c["difficulty"], c["acRate"], topic_count, user_avg_difficulty
            )
            X = pd.DataFrame([row])[FEATURE_COLUMNS]
            probability = model.predict_proba(X)[0][1]  # probability of class "1" (good next problem)

            scored.append({
                "title": c["title"],
                "difficulty": c["difficulty"],
                "acceptance_rate": round(c["acRate"], 1),
                "url": f"https://leetcode.com/problems/{c['titleSlug']}/",
                "score": round(probability, 4)
            })

        scored.sort(key=lambda x: -x["score"])
        top_results = scored[:top_n]

        # Rescale scores to a relative confidence within this candidate pool,
        # since raw probabilities are tiny and not meaningful in isolation
        # (see project notes: model was trained on very few positive examples).
        if top_results:
            max_score = top_results[0]["score"]
            min_score = top_results[-1]["score"]
            score_range = max_score - min_score if max_score != min_score else 1
            for r in top_results:
                r["relative_confidence"] = round(((r["score"] - min_score) / score_range) * 100, 1)

        return top_results


def print_recommendations(username: str, topic: str, top_n: int = 5):
    results = recommend_problems(username, topic, top_n)
    print(f"\n🎯 Top {len(results)} recommendations for '{topic}' — user: {username}\n")
    for i, r in enumerate(results, 1):
        print(f"{i}. {r['title']} ({r['difficulty']}) | Relevance: {r['relative_confidence']}% | Acceptance: {r['acceptance_rate']}%")
        print(f"   {r['url']}")


if __name__ == "__main__":
    username = input("Enter username: ")
    topic = input("Enter topic to get recommendations for (e.g., 'Trie', 'Heap (Priority Queue)'): ")
    top_n = int(input("How many recommendations? "))
    print_recommendations(username, topic, top_n)