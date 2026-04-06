import streamlit as st
import requests
import pandas as pd

# -----------------------------
# CONFIG
# -----------------------------
st.set_page_config(page_title="Search Demand Intelligence", layout="wide")
HEADERS = {"User-Agent": "Mozilla/5.0"}

# -----------------------------
# AUTOCOMPLETE
# -----------------------------
@st.cache_data(ttl=86400)
def get_autocomplete(query):
    try:
        url = f"https://suggestqueries.google.com/complete/search?client=firefox&q={query}"
        res = requests.get(url, headers=HEADERS, timeout=3)
        return res.json()[1]
    except:
        return []

# -----------------------------
# CLEANING
# -----------------------------
def clean_queries_preserve_order(queries):
    seen = set()
    cleaned = []

    for q in queries:
        q = q.lower().strip()

        if len(q) < 5:
            continue
        if q in seen:
            continue
        if q.endswith((" a", " b", " c")):
            continue
        if len(q.split()) < 2:
            continue

        seen.add(q)
        cleaned.append(q)

    return cleaned

# -----------------------------
# INTENT
# -----------------------------
def detect_intent(q):
    if "vs" in q:
        return "Comparison"
    if any(x in q for x in ["best", "price", "cost", "review", "pricing"]):
        return "Commercial"
    if any(x in q for x in ["how", "what"]):
        return "Informational"
    return "Exploration"

# -----------------------------
# ACTION
# -----------------------------
def map_action(q):
    if "vs" in q:
        return "Create comparison section/page"
    if any(x in q for x in ["best", "price", "cost", "review", "pricing"]):
        return "Optimize landing page (pricing, CTA, trust)"
    if any(x in q for x in ["how", "what"]):
        return "Add guide, FAQ, or tutorial"
    return "Expand supporting content / internal links"

# -----------------------------
# SCORING
# -----------------------------
def score_query(q, global_pos, prefix_rank):
    score = 0

    score += max(12 - prefix_rank, 1)
    score += max(6 - global_pos // 5, 1)

    if any(x in q for x in ["best", "price", "cost", "review", "pricing"]):
        score += 6
    elif "vs" in q:
        score += 5
    elif any(x in q for x in ["how", "what"]):
        score += 3

    wc = len(q.split())
    if 2 <= wc <= 6:
        score += 2

    return score

# -----------------------------
# FAN-OUT
# -----------------------------
def get_top_queries(keyword):
    collected = []

    for c in "abcdefghijklmnopqrstuvwxyz0123456789":
        suggestions = get_autocomplete(f"{keyword} {c}")

        for rank, q in enumerate(suggestions):
            collected.append((q, rank))

    queries_only = [q for q, _ in collected]
    cleaned = clean_queries_preserve_order(queries_only)

    rank_map = {}
    for q, r in collected:
        q_clean = q.lower().strip()
        if q_clean not in rank_map:
            rank_map[q_clean] = r

    scored = []
    for i, q in enumerate(cleaned):
        prefix_rank = rank_map.get(q, 10)
        s = score_query(q, i, prefix_rank)
        scored.append((q, s, detect_intent(q)))

    scored_sorted = sorted(scored, key=lambda x: x[1], reverse=True)

    buckets = {
        "Commercial": [],
        "Comparison": [],
        "Informational": [],
        "Exploration": []
    }

    for q, s, intent in scored_sorted:
        buckets[intent].append((q, s))

    final = []

    for intent in ["Commercial", "Comparison", "Informational"]:
        if buckets[intent]:
            final.append(buckets[intent][0])

    remaining = []
    for b in buckets.values():
        remaining.extend(b)

    remaining_sorted = sorted(remaining, key=lambda x: x[1], reverse=True)

    for item in remaining_sorted:
        if item not in final:
            final.append(item)
        if len(final) >= 15:
            break

    return [q for q, _ in final[:15]]

# -----------------------------
# UI
# -----------------------------
st.title("🔍 Search Demand Intelligence Layer")

# -----------------------------
# GUIDANCE
# -----------------------------
col1, col2 = st.columns(2)

with col1:
    st.markdown("### 🎯 What is this tool?")
    st.markdown("""
- Surfaces real user search demand from Google  
- Identifies missed optimization opportunities  
- Works across content, product, and SEO workflows  
- Uses only real autocomplete data (no hallucination)
""")

    st.markdown("### 🧭 When to use it?")
    st.markdown("""
- Before creating new content  
- While optimizing existing pages  
- During SEO audits  
- For landing/product page improvements  
""")

with col2:
    st.markdown("### ⚙️ How does it work?")
    st.markdown("""
- Pulls queries from Google Autocomplete  
- Expands using a–z, 0–9 variations  
- Cleans and ranks queries by position + intent  
- Returns top 15 high-value queries  
""")

    st.markdown("### 📊 How to use output?")
    st.markdown("""
- Add missing sections (FAQs, comparisons)  
- Improve landing pages (pricing, trust signals)  
- Build new content where gaps exist  
- Strengthen internal linking  
""")

st.markdown("---")

# -----------------------------
# INPUT
# -----------------------------
keyword = st.text_input("Enter topic", placeholder="e.g. woocommerce hosting")
analyze = st.button("🚀 Analyze")

# -----------------------------
# MAIN OUTPUT
# -----------------------------
if analyze and keyword:

    queries = get_top_queries(keyword)

    data = []
    for q in queries:
        data.append({
            "Query": q,
            "Intent": detect_intent(q),
            "Recommended Action": map_action(q)
        })

    df = pd.DataFrame(data)

    st.subheader("Top 15 Query Opportunities")
    st.dataframe(df, use_container_width=True)

    st.download_button(
        "⬇️ Download CSV",
        data=df.to_csv(index=False),
        file_name="query_insights.csv"
    )