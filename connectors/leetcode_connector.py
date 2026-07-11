import requests

LEETCODE_GRAPHQL_URL = "https://leetcode.com/graphql"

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

if __name__ == "__main__":
    username = input("Enter your LeetCode username: ")
    stats = get_user_solved_stats(username)
    print(stats)