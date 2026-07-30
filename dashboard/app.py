import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import plotly.express as px

from etl.sync_leetcode import sync_user
from analytics.mastery import get_user_profile_stats
from ml.recommend import recommend_problems
from connectors.leetcode_connector import username_exists

st.set_page_config(page_title="LeetCoach", page_icon="", layout="wide")

st.title("LeetCoach — AI-Powered Competitive Programming Coach")
st.caption("Analyze • Learn • Improve • Compete")

# --- Sidebar: username input ---
with st.sidebar:
    st.header("Profile")
    username = st.text_input("LeetCode Username", value="", placeholder="e.g. leetcode_username")

    with st.expander("🔑 Enable full history sync (optional)"):
        st.markdown("""
        By default, only your ~20 most recent solves can be synced (LeetCode's public API limit).
        To sync your **complete** solving history, provide your session cookies below.
        These are used only for this session and are never saved to disk.

        **How to get your cookies:**
        1. Log into [leetcode.com](https://leetcode.com) in Chrome/Edge
        2. Press `F12` to open DevTools → go to **Application** tab
        3. In the left sidebar, expand **Cookies** → click `https://leetcode.com`
        4. Find and copy the **Value** of:
           - `LEETCODE_SESSION`
           - `csrftoken`
        5. Paste them below
        """)
        session_cookie_input = st.text_input("LEETCODE_SESSION", type="password", key="session_cookie")
        csrf_token_input = st.text_input("csrftoken", type="password", key="csrf_token")

    sync_clicked = st.button("🔄 Sync Data", use_container_width=True)

if sync_clicked:
    if not username.strip():
        st.sidebar.error("Please enter a username.")
    elif not username_exists(username):
        st.sidebar.error(f"Username '{username}' not found on LeetCode.")
    else:
        if session_cookie_input and csrf_token_input:
            st.sidebar.warning("⏳ First-time full sync can take 3-5 minutes.")
        with st.spinner(f"Syncing data for {username}..."):
            try:
                sync_user(
                    username,
                    session_cookie=session_cookie_input or None,
                    csrf_token=csrf_token_input or None
                )
                st.sidebar.success("Sync complete!")
            except Exception as e:
                st.sidebar.error(f"Sync failed: {e}")

if not username.strip():
    st.info("Enter a LeetCode username in the sidebar to get started.")
    st.stop()

if not username_exists(username):
    st.error(f"Username '{username}' not found on LeetCode. Please check the spelling.")
    st.stop()

# --- Load profile stats ---
try:
    with st.spinner("Loading profile stats..."):
        stats = get_user_profile_stats(username)
except Exception as e:
    st.error(f"Could not load stats for '{username}': {e}")
    st.info("Try clicking 'Sync Data' in the sidebar first.")
    st.stop()

# --- Section 1: Overview ---
st.header("Profile Overview")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Solved", stats["total_solved"])
col2.metric("Easy", stats["difficulty_breakdown"].get("Easy", 0))
col3.metric("Medium", stats["difficulty_breakdown"].get("Medium", 0))
col4.metric("Hard", stats["difficulty_breakdown"].get("Hard", 0))

diff_df = pd.DataFrame([
    {"Difficulty": k, "Count": v} for k, v in stats["difficulty_breakdown"].items()
])
fig_diff = px.pie(diff_df, names="Difficulty", values="Count", title="Difficulty Distribution",
                   color="Difficulty",
                   color_discrete_map={"Easy": "#00b894", "Medium": "#fdcb6e", "Hard": "#e17055"})
st.plotly_chart(fig_diff, use_container_width=True)

# --- Section 2: Topic Mastery ---
st.header("Topic Mastery")

mastery_df = pd.DataFrame([
    {"Topic": topic, "Solved": info["solved_count"], "Level": info["mastery_level"]}
    for topic, info in stats["topic_mastery"].items()
])

level_colors = {
    "Strong": "#00b894", "Intermediate": "#0984e3",
    "Beginner": "#fdcb6e", "Not Started": "#d63031"
}

fig_mastery = px.bar(
    mastery_df.sort_values("Solved", ascending=True).tail(20),
    x="Solved", y="Topic", color="Level", orientation="h",
    color_discrete_map=level_colors,
    title="Top 20 Topics by Solved Count"
)
st.plotly_chart(fig_mastery, use_container_width=True)

col_a, col_b = st.columns(2)
with col_a:
    st.subheader(" Strong Topics")
    strong = mastery_df[mastery_df["Level"] == "Strong"].sort_values("Solved", ascending=False)
    st.dataframe(strong, use_container_width=True, hide_index=True)

with col_b:
    st.subheader("Weak / Not Started Topics")
    weak = mastery_df[mastery_df["Level"].isin(["Beginner", "Not Started"])].sort_values("Solved")
    st.dataframe(weak, use_container_width=True, hide_index=True)

# --- Section 3: Recommendations ---
st.header(" Get Problem Recommendations")

weak_topic_names = weak["Topic"].tolist()
default_topic = weak_topic_names[0] if weak_topic_names else "Array"

col_topic, col_n = st.columns([3, 1])
with col_topic:
    chosen_topic = st.selectbox(
        "Choose a topic to master",
        options=sorted(mastery_df["Topic"].tolist()),
        index=sorted(mastery_df["Topic"].tolist()).index(default_topic) if default_topic in mastery_df["Topic"].tolist() else 0
    )
with col_n:
    top_n = st.slider("How many?", min_value=3, max_value=15, value=5)

if st.button("Get Recommendations", type="primary"):
    with st.spinner(f"Finding the best problems for '{chosen_topic}'..."):
        try:
            results = recommend_problems(username, chosen_topic, top_n)
            if not results:
                st.warning("No unsolved problems found for this topic — you may have solved them all!")
            else:
                for i, r in enumerate(results, 1):
                    with st.container(border=True):
                        c1, c2, c3 = st.columns([3, 1, 1])
                        c1.markdown(f"**{i}. [{r['title']}]({r['url']})**")
                        c2.markdown(f"`{r['difficulty']}`")
                        c3.markdown(f"Relevance: **{r['relative_confidence']}%**")
                        st.progress(r['relative_confidence'] / 100)
        except Exception as e:
            st.error(f"Could not generate recommendations: {e}")

st.divider()
st.caption("LeetCoach — Final Year B.Tech Capstone Project")