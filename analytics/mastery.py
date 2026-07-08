from connectors.leetcode_connector import get_tag_problem_counts, get_user_solved_stats

# All known DSA topics we care about (master reference list)
MASTER_TOPICS = [
    "Array", "String", "Hash Table", "Two Pointers", "Sliding Window",
    "Stack", "Queue", "Linked List", "Tree", "Binary Tree", "Binary Search Tree",
    "Graph Theory", "Depth-First Search", "Breadth-First Search", "Union-Find",
    "Topological Sort", "Shortest Path", "Dynamic Programming", "Greedy",
    "Backtracking", "Binary Search", "Bit Manipulation", "Math", "Sorting",
    "Heap (Priority Queue)", "Trie", "Recursion", "Divide and Conquer",
    "Monotonic Stack", "Segment Tree", "Binary Indexed Tree", "Matrix",
    "Simulation", "Design", "Rolling Hash", "Quickselect"
]


def get_mastery_level(solved_count: int) -> str:
    if solved_count == 0:
        return "Not Started"
    elif solved_count <= 5:
        return "Beginner"
    elif solved_count <= 20:
        return "Intermediate"
    else:
        return "Strong"


def get_user_profile_stats(username: str):
    overall = get_user_solved_stats(username)
    tag_counts = get_tag_problem_counts(username)

    difficulty_breakdown = {
        entry["difficulty"]: entry["count"]
        for entry in overall["submitStatsGlobal"]["acSubmissionNum"]
        if entry["difficulty"] != "All"
    }
    total_solved = next(
        e["count"] for e in overall["submitStatsGlobal"]["acSubmissionNum"] if e["difficulty"] == "All"
    )

    topic_mastery = {}
    for topic in MASTER_TOPICS:
        count = tag_counts.get(topic, 0)
        topic_mastery[topic] = {
            "solved_count": count,
            "mastery_level": get_mastery_level(count)
        }

    # Also include any topics LeetCode returned that weren't in our master list (edge cases)
    for topic, count in tag_counts.items():
        if topic not in topic_mastery:
            topic_mastery[topic] = {
                "solved_count": count,
                "mastery_level": get_mastery_level(count)
            }

    sorted_mastery = dict(sorted(topic_mastery.items(), key=lambda x: -x[1]["solved_count"]))

    return {
        "username": username,
        "total_solved": total_solved,
        "difficulty_breakdown": difficulty_breakdown,
        "topic_mastery": sorted_mastery
    }


def print_profile_report(username: str):
    stats = get_user_profile_stats(username)

    print(f"\n📊 Profile Report: {stats['username']}")
    print(f"Total Solved: {stats['total_solved']}")
    print(f"  Easy: {stats['difficulty_breakdown'].get('Easy', 0)} | "
          f"Medium: {stats['difficulty_breakdown'].get('Medium', 0)} | "
          f"Hard: {stats['difficulty_breakdown'].get('Hard', 0)}")

    print("\n🧠 Topic Mastery:")
    for topic, info in stats["topic_mastery"].items():
        print(f"  {topic:30s} | Solved: {info['solved_count']:4d} | Level: {info['mastery_level']}")

    print("\n❌ Not Started / Weak Topics:")
    weak = {t: i for t, i in stats["topic_mastery"].items() if i["mastery_level"] in ("Not Started", "Beginner")}
    for topic, info in weak.items():
        print(f"  {topic:30s} | Solved: {info['solved_count']:4d} | Level: {info['mastery_level']}")


if __name__ == "__main__":
    username = input("Enter username to analyze: ")
    print_profile_report(username)