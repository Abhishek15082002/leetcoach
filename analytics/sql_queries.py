from sqlalchemy import text
from database.connection import engine


QUERIES = {
    "solves_per_difficulty_per_user": """
        SELECT u.username, p.difficulty, COUNT(*) AS solved_count
        FROM submissions s
        JOIN users u ON s.user_id = u.id
        JOIN problems p ON s.problem_id = p.id
        GROUP BY u.username, p.difficulty
        ORDER BY u.username, p.difficulty;
    """,

    "top_5_topics_per_user": """
        WITH topic_counts AS (
            SELECT u.username, t.name AS topic, COUNT(*) AS solved_count,
                   RANK() OVER (PARTITION BY u.username ORDER BY COUNT(*) DESC) AS topic_rank
            FROM submissions s
            JOIN users u ON s.user_id = u.id
            JOIN problems p ON s.problem_id = p.id
            JOIN problem_tags pt ON p.id = pt.problem_id
            JOIN tags t ON pt.tag_id = t.id
            GROUP BY u.username, t.name
        )
        SELECT username, topic, solved_count, topic_rank
        FROM topic_counts
        WHERE topic_rank <= 5
        ORDER BY username, topic_rank;
    """,

    "solving_streak_days": """
        WITH daily_solves AS (
            SELECT u.username, DATE(s.submitted_at) AS solve_date
            FROM submissions s
            JOIN users u ON s.user_id = u.id
            GROUP BY u.username, DATE(s.submitted_at)
        ),
        ranked AS (
            SELECT username, solve_date,
                   solve_date - (ROW_NUMBER() OVER (PARTITION BY username ORDER BY solve_date))::int AS grp
            FROM daily_solves
        )
        SELECT username, MIN(solve_date) AS streak_start, MAX(solve_date) AS streak_end,
               COUNT(*) AS streak_length
        FROM ranked
        GROUP BY username, grp
        ORDER BY username, streak_length DESC;
    """,

    "problem_difficulty_distribution": """
        SELECT difficulty, COUNT(*) AS total_problems,
               ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS percentage
        FROM problems
        GROUP BY difficulty
        ORDER BY
            CASE difficulty WHEN 'Easy' THEN 1 WHEN 'Medium' THEN 2 WHEN 'Hard' THEN 3 END;
    """,

    "most_common_tags_overall": """
        SELECT t.name AS topic, COUNT(*) AS problem_count
        FROM problem_tags pt
        JOIN tags t ON pt.tag_id = t.id
        GROUP BY t.name
        ORDER BY problem_count DESC
        LIMIT 10;
    """,

    "user_solve_timeline_with_lag": """
        SELECT u.username, p.title, s.submitted_at,
               LAG(s.submitted_at) OVER (PARTITION BY u.username ORDER BY s.submitted_at) AS previous_solve,
               s.submitted_at - LAG(s.submitted_at) OVER (PARTITION BY u.username ORDER BY s.submitted_at) AS gap
        FROM submissions s
        JOIN users u ON s.user_id = u.id
        JOIN problems p ON s.problem_id = p.id
        ORDER BY u.username, s.submitted_at;
    """,
}


def run_query(name: str):
    if name not in QUERIES:
        raise ValueError(f"Unknown query '{name}'. Available: {list(QUERIES.keys())}")

    with engine.connect() as conn:
        result = conn.execute(text(QUERIES[name]))
        rows = result.fetchall()
        columns = result.keys()
        return columns, rows


def print_query(name: str, limit: int = 20):
    columns, rows = run_query(name)
    print(f"\n📊 Query: {name}")
    print(" | ".join(columns))
    print("-" * 80)
    for row in rows[:limit]:
        print(" | ".join(str(v) for v in row))
    print(f"\n({len(rows)} total rows, showing first {min(limit, len(rows))})")


if __name__ == "__main__":
    print("Available queries:")
    for name in QUERIES:
        print(f"  - {name}")
    query_name = input("\nEnter query name to run: ")
    print_query(query_name)