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

if __name__ == "__main__":
    username = input("Enter your LeetCode username: ")
    stats = get_user_solved_stats(username)
    print(stats)