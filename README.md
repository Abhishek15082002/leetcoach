# LeetCoach — AI-Powered Competitive Programming Coach

LeetCoach analyzes a LeetCode user's solving history, identifies topic-level strengths and weaknesses, and recommends the next problems to solve using a machine learning ranking model trained on the user's own data.

## Tech Stack

- **Language:** Python 3.14
- **Database:** PostgreSQL (hosted on Supabase, accessed via connection pooler)
- **ORM:** SQLAlchemy
- **ML:** scikit-learn (Gradient Boosting Classifier)
- **Data source:** LeetCode's public and authenticated GraphQL API

## Architecture

```
LeetCode (GraphQL API)
        │
        ▼
connectors/leetcode_connector.py   — API layer (public + authenticated queries)
        │
        ▼
etl/sync_leetcode.py               — ETL: fetch, dedupe, persist to DB
        │
        ▼
database/ (models, connection)     — PostgreSQL via SQLAlchemy ORM
        │
        ├──▶ analytics/mastery.py       — per-topic mastery scoring (uses live API)
        ├──▶ analytics/sql_queries.py   — raw SQL analytics (window functions, CTEs)
        └──▶ ml/                        — training data, model training, recommendations
```

## Database Schema

- **Platform** — competitive programming platform (LeetCode; designed to support others later)
- **User** — synced user, scoped to a platform
- **Problem** — a problem, with difficulty and platform reference
- **Tag** — a topic (e.g., "Graph Theory", "Dynamic Programming")
- **problem_tags** — many-to-many join table (a problem can have multiple topics)
- **Submission** — a user's accepted submission of a problem

All foreign keys use `ondelete="CASCADE"` so deleting a user/platform cleanly removes dependent rows.

## Setup

1. Clone the repo and create a virtual environment:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Create a `.env` file with:
   ```
   DATABASE_URL=your_supabase_pooler_connection_string
   LEETCODE_SESSION=your_leetcode_session_cookie      # optional, enables full history sync
   LEETCODE_CSRF_TOKEN=your_leetcode_csrf_token        # optional, enables full history sync
   ```

3. Create tables and seed the platform:
   ```
   python -m database.create_tables
   python -m database.seed
   ```

4. Sync a user:
   ```
   python -m etl.sync_leetcode
   ```

5. View mastery report:
   ```
   python -m analytics.mastery
   ```

6. Train the recommendation model:
   ```
   python -m ml.build_training_data
   python -m ml.train_model
   ```

7. Get recommendations:
   ```
   python -m ml.recommend
   ```

## Key Design Decisions

**Dual sync strategy (authenticated vs. public):** LeetCode's public API caps recent-submission queries at ~20 items. For the account whose session cookie is configured in `.env`, we use LeetCode's authenticated `submissionList` query to fetch the complete solve history (~470 problems). For any other username, the system automatically falls back to the public API (20-item cap) — it verifies cookie identity via LeetCode's `userStatus` query before ever using the authenticated path, preventing one user's data from being mislabeled under another user's username.

**Mastery scoring uses live API data, not synced DB data:** Per-topic mastery is computed from LeetCode's `tagProblemCounts` endpoint, which reflects a user's true complete solve history regardless of what's been synced into our database. This keeps mastery scores accurate even before/without a full sync. The synced database (`Submissions`/`Problems` tables) is used separately, primarily to build the ML training dataset.

**Many-to-many tags:** A problem can belong to multiple topics (e.g., "Cheapest Flights Within K Stops" is tagged Graph Theory, DP, and Shortest Path simultaneously). Modeling this as a single `topic_tag` column would lose information; we use a proper association table instead.

**ML recommendation approach:** With only one real user's labeled data available, we frame recommendation as binary classification: the user's solved problems are positive examples, and unsolved problems sampled from the same topics are negative examples (a standard negative-sampling technique). A Gradient Boosting Classifier is trained on features including difficulty, acceptance rate, and the user's historical solve count in that topic. Scores are rescaled to a relative confidence within each candidate pool, since raw probabilities are not meaningful in isolation for a small dataset.

## Known Limitations

- **Full history sync only works for the account whose session cookie is configured.** Other users are limited to LeetCode's public API (~20 most recent accepted submissions). A future improvement would let each user provide their own session cookie at sync time.
- **ML training data is currently limited to one fully-synced user.** Recommendation quality would improve significantly with more users' full histories to train on.
- **Session cookies expire** and need periodic manual refresh from the browser.
- **No official LeetCode API exists** — this project uses LeetCode's own internal GraphQL endpoint (the same one their website uses), which is unofficial and could change without notice.
- **Multi-platform support (Codeforces, CodeChef, etc.) is architected for but not implemented.** The `Platform` table and platform-scoped foreign keys make adding a new platform's connector straightforward without schema changes.

## Project Status

Backend (database, ETL, mastery scoring, ML recommendation engine, SQL analytics) is complete and tested with real data across two users. Streamlit dashboard UI is in progress.