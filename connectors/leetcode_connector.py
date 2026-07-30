import os
import requests
from dotenv import load_dotenv
import re
load_dotenv()

LEETCODE_GRAPHQL_URL = "https://leetcode.com/graphql"
# Known LeetCode topic tags -> correct slug mapping (covers common aliases too)
# KNOWN_TOPIC_SLUGS = {
#     "array": "array", "string": "string", "hash table": "hash-table",
#     "dynamic programming": "dynamic-programming", "dp": "dynamic-programming",
#     "math": "math", "sorting": "sorting", "greedy": "greedy",
#     "depth-first search": "depth-first-search", "dfs": "depth-first-search",
#     "breadth-first search": "breadth-first-search", "bfs": "breadth-first-search",
#     "binary search": "binary-search", "tree": "tree", "binary tree": "binary-tree",
#     "matrix": "matrix", "two pointers": "two-pointers", "bit manipulation": "bit-manipulation",
#     "stack": "stack", "heap (priority queue)": "heap-priority-queue", "heap": "heap-priority-queue",
#     "graph theory": "graph", "graph": "graph", "design": "design",
#     "sliding window": "sliding-window", "backtracking": "backtracking",
#     "union-find": "union-find", "dsu": "union-find", "disjoint set": "union-find",
#     "trie": "trie", "recursion": "recursion", "divide and conquer": "divide-and-conquer",
#     "topological sort": "topological-sort", "shortest path": "shortest-path",
#     "linked list": "linked-list", "queue": "queue", "monotonic stack": "monotonic-stack",
#     "segment tree": "segment-tree", "binary indexed tree": "binary-indexed-tree",
#     "simulation": "simulation", "counting": "counting", "prefix sum": "prefix-sum",
# }

def username_exists(username: str) -> bool:
    """
    Checks if a LeetCode username is valid/exists using a lightweight query.
    """
    query = """
    query userExists($username: String!) {
      matchedUser(username: $username) {
        username
      }
    }
    """
    variables = {"username": username}
    try:
        response = requests.post(
            LEETCODE_GRAPHQL_URL,
            json={"query": query, "variables": variables},
            headers={"Content-Type": "application/json"}
        )
        response.raise_for_status()
        data = response.json()
        return data["data"]["matchedUser"] is not None
    except Exception:
        return False
    



def resolve_topic_slug(topic_input: str) -> str:
    """
    Converts a topic display name into LeetCode's slug format.
    E.g. "Binary Search Tree" -> "binary-search-tree"
         "Heap (Priority Queue)" -> "heap-priority-queue"
         "Union-Find" -> "union-find"
    """
    # Common aliases that don't follow the simple slugify pattern
    aliases = {
        "dsu": "union-find",
        "disjoint set": "union-find",
        "dfs": "depth-first-search",
        "bfs": "breadth-first-search",
        "dp": "dynamic-programming",
    }
    key = topic_input.strip().lower()
    if key in aliases:
        return aliases[key]

    slug = key
    slug = re.sub(r"[()]", "", slug)          # remove parentheses
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)  # remove other special chars
    slug = re.sub(r"\s+", "-", slug.strip())  # spaces -> hyphens
    return slug

def get_authenticated_username(session_cookie: str = None, csrf_token: str = None):
    """
    Returns the username currently logged in via the given (or .env) session cookie,
    or None if not authenticated / cookies missing/invalid.
    """
    session_cookie = session_cookie or os.getenv("LEETCODE_SESSION")
    csrf_token = csrf_token or os.getenv("LEETCODE_CSRF_TOKEN")

    if not session_cookie or not csrf_token:
        return None

    headers = {
        "Content-Type": "application/json",
        "Cookie": f"LEETCODE_SESSION={session_cookie}; csrftoken={csrf_token}",
        "x-csrftoken": csrf_token,
        "Referer": "https://leetcode.com",
    }
    query = """
    query globalData {
      userStatus {
        username
        isSignedIn
      }
    }
    """
    try:
        response = requests.post(LEETCODE_GRAPHQL_URL, json={"query": query}, headers=headers)
        response.raise_for_status()
        data = response.json()
        status = data["data"]["userStatus"]
        return status["username"] if status["isSignedIn"] else None
    except Exception:
        return None

def get_user_solved_stats(username: str):
    query = """
    query userProblemsSolved($username: String!) {
      matchedUser(username: $username) {
        username
        submitStatsGlobal {
          acSubmissionNum {
            difficulty
            count
          }
        }
      }
    }
    """
    variables = {"username": username}
    response = requests.post(
        LEETCODE_GRAPHQL_URL,
        json={"query": query, "variables": variables},
        headers={"Content-Type": "application/json"}
    )
    response.raise_for_status()
    data = response.json()
    return data["data"]["matchedUser"]


def get_recent_accepted_submissions(username: str, limit: int = 20):
    query = """
    query recentAcSubmissions($username: String!, $limit: Int!) {
      recentAcSubmissionList(username: $username, limit: $limit) {
        title
        titleSlug
        timestamp
      }
    }
    """
    variables = {"username": username, "limit": limit}
    response = requests.post(
        LEETCODE_GRAPHQL_URL,
        json={"query": query, "variables": variables},
        headers={"Content-Type": "application/json"}
    )
    response.raise_for_status()
    data = response.json()
    return data["data"]["recentAcSubmissionList"]


def get_problem_details(title_slug: str):
    query = """
    query questionDetail($titleSlug: String!) {
      question(titleSlug: $titleSlug) {
        title
        difficulty
        acRate
        topicTags {
          name
        }
      }
    }
    """
    variables = {"titleSlug": title_slug}
    response = requests.post(
        LEETCODE_GRAPHQL_URL,
        json={"query": query, "variables": variables},
        headers={"Content-Type": "application/json"}
    )
    response.raise_for_status()
    data = response.json()
    return data["data"]["question"]


def get_problems_by_topic(topic_slug: str, limit: int = 15):
    query = """
    query problemsetQuestionList($categorySlug: String, $limit: Int, $skip: Int, $filters: QuestionListFilterInput) {
      problemsetQuestionList: questionList(
        categorySlug: $categorySlug
        limit: $limit
        skip: $skip
        filters: $filters
      ) {
        total: totalNum
        questions: data {
          acRate
          difficulty
          frontendQuestionId: questionFrontendId
          title
          titleSlug
          paidOnly: isPaidOnly
        }
      }
    }
    """
    variables = {
        "categorySlug": "",
        "skip": 0,
        "limit": limit,
        "filters": {"tags": [topic_slug]}
    }
    response = requests.post(
        LEETCODE_GRAPHQL_URL,
        json={"query": query, "variables": variables},
        headers={"Content-Type": "application/json"}
    )
    response.raise_for_status()
    data = response.json()
    questions = data["data"]["problemsetQuestionList"]["questions"]

    # Filter out paid-only problems, sort by difficulty then acceptance rate
    difficulty_order = {"Easy": 0, "Medium": 1, "Hard": 2}
    free_questions = [q for q in questions if not q["paidOnly"]]
    free_questions.sort(key=lambda q: (difficulty_order.get(q["difficulty"], 3), -q["acRate"]))
    return free_questions


def get_tag_problem_counts(username: str):
    query = """
    query skillStats($username: String!) {
      matchedUser(username: $username) {
        tagProblemCounts {
          advanced { tagName problemsSolved }
          intermediate { tagName problemsSolved }
          fundamental { tagName problemsSolved }
        }
      }
    }
    """
    variables = {"username": username}
    response = requests.post(
        LEETCODE_GRAPHQL_URL,
        json={"query": query, "variables": variables},
        headers={"Content-Type": "application/json"}
    )
    response.raise_for_status()
    data = response.json()
    tag_counts = data["data"]["matchedUser"]["tagProblemCounts"]

    combined = {}
    for bucket in ["fundamental", "intermediate", "advanced"]:
        for entry in tag_counts[bucket]:
            combined[entry["tagName"]] = entry["problemsSolved"]
    return combined

def get_full_submission_history(max_pages: int = 150, session_cookie: str = None, csrf_token: str = None):
    """
    Fetches the AUTHENTICATED user's full accepted submission history.
    Accepts optional session_cookie/csrf_token; falls back to .env if not given.
    """
    session_cookie = session_cookie or os.getenv("LEETCODE_SESSION")
    csrf_token = csrf_token or os.getenv("LEETCODE_CSRF_TOKEN")

    if not session_cookie or not csrf_token:
        raise Exception("Missing LEETCODE_SESSION or LEETCODE_CSRF_TOKEN")

    headers = {
        "Content-Type": "application/json",
        "Cookie": f"LEETCODE_SESSION={session_cookie}; csrftoken={csrf_token}",
        "x-csrftoken": csrf_token,
        "Referer": "https://leetcode.com",
    }
    query = """
    query submissionList($offset: Int!, $limit: Int!, $lastKey: String, $questionSlug: String) {
      submissionList(offset: $offset, limit: $limit, lastKey: $lastKey, questionSlug: $questionSlug) {
        lastKey
        hasNext
        submissions {
          title
          titleSlug
          timestamp
          statusDisplay
          lang
        }
      }
    }
    """
    all_submissions = []
    offset = 0
    last_key = None
    page = 0

    while page < max_pages:
        variables = {"offset": offset, "limit": 20, "lastKey": last_key, "questionSlug": ""}
        response = requests.post(LEETCODE_GRAPHQL_URL, json={"query": query, "variables": variables}, headers=headers)
        response.raise_for_status()
        data = response.json()
        if "errors" in data:
            raise Exception(f"LeetCode API error: {data['errors']}")
        result = data["data"]["submissionList"]
        accepted = [s for s in result["submissions"] if s["statusDisplay"] == "Accepted"]
        all_submissions.extend(accepted)
        if not result["hasNext"]:
            break
        last_key = result["lastKey"]
        offset += 20
        page += 1

    return all_submissions


if __name__ == "__main__":
    username = input("Enter your LeetCode username: ")
    stats = get_user_solved_stats(username)
    print(stats)