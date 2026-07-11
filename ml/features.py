DIFFICULTY_MAP = {"Easy": 0, "Medium": 1, "Hard": 2}


def encode_difficulty(difficulty: str) -> int:
    return DIFFICULTY_MAP.get(difficulty, 1)


def build_feature_row(difficulty: str, acceptance_rate: float, user_topic_solved_count: int, user_avg_difficulty: float):
    diff_encoded = encode_difficulty(difficulty)
    return {
        "difficulty_encoded": diff_encoded,
        "acceptance_rate": acceptance_rate,
        "user_topic_solved_count": user_topic_solved_count,
        "difficulty_gap": diff_encoded - user_avg_difficulty,
    }


FEATURE_COLUMNS = ["difficulty_encoded", "acceptance_rate", "user_topic_solved_count", "difficulty_gap"]