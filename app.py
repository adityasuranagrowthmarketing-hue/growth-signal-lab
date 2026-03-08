import streamlit as st
from openai import OpenAI
import requests
from bs4 import BeautifulSoup
import re

# --------------------------------
# OPENAI CLIENT (PUT YOUR KEY HERE)
# --------------------------------

import os
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# --------------------------------
# PAGE CONFIG
# --------------------------------

st.set_page_config(page_title="Growth Signal Lab", layout="wide")

# --------------------------------
# HEADER
# --------------------------------

st.title("🚀 Growth Signal Lab")

st.markdown("""
Growth teams often spot signals first in their dashboards.

• conversion rates shift  
• email engagement drops  
• acquisition costs increase  

Internal data tells you **what changed — but not always why**.

This tool combines:

• internal performance signals  
• company website positioning  
• competitor context  
• search demand signals  
• customer review sentiment  

to surface **possible explanations and experiments to test next.**
""")

st.divider()

# --------------------------------
# INPUTS
# --------------------------------

website = st.text_input("Company website", placeholder="https://company.com")

signal = st.text_input(
    "Observed signal",
    placeholder="Example: Facebook CPA increased"
)

metric_change = st.text_input(
    "Metric movement",
    placeholder="Example: CPA +20%, CTR +10%, Conversion rate -10%"
)

channel = st.selectbox(
    "Channel",
    ["Email","Paid Ads","SEO","Website","Social","Referral"]
)

timeline = st.text_input(
    "When did you notice this signal?",
    placeholder="Example: last 2 weeks"
)

industry = st.text_input(
    "Industry (optional)",
    placeholder="Example: fintech consumer lending"
)

st.markdown("### Competitors (optional)")

comp1 = st.text_input("Competitor website 1")
comp2 = st.text_input("Competitor website 2")

review_page = st.text_input(
    "Review page (Trustpilot / Google Reviews / G2 etc)"
)

st.divider()

# --------------------------------
# SCRAPERS
# --------------------------------

def scrape_website(url):

    if not url:
        return ""

    try:

        r = requests.get(url, timeout=10)

        soup = BeautifulSoup(r.text, "html.parser")

        text = " ".join(
            [p.get_text() for p in soup.select("p") if len(p.get_text()) > 40]
        )

        return text[:4000]

    except:
        return ""


def get_search_signals(domain):

    try:

        brand = domain.replace("https://","").replace("http://","")
        brand = brand.replace("www.","").split(".")[0]

        url = f"https://suggestqueries.google.com/complete/search?client=firefox&q={brand}"

        r = requests.get(url, timeout=10)

        suggestions = r.json()[1]

        clean = []

        for s in suggestions:

            s = s.lower()

            if (
                "www" not in s
                and ".com" not in s
                and ".co" not in s
                and "/" not in s
            ):
                clean.append(s)

        return clean[:5]

    except:
        return []


def scrape_reviews(url):

    if not url:
        return ""

    try:

        r = requests.get(url, timeout=10)

        soup = BeautifulSoup(r.text, "html.parser")

        reviews = soup.find_all("p")

        review_text = " ".join([rev.get_text() for rev in reviews])

        return review_text[:2000]

    except:
        return ""

# --------------------------------
# SIGNAL STRENGTH
# --------------------------------

def signal_strength(metric_text):

    nums = re.findall(r"\d+", metric_text)

    if not nums:
        return "Low"

    values = [int(n) for n in nums]

    avg = sum(values)/len(values)

    if avg >= 15:
        return "High"

    elif avg >= 5:
        return "Medium"

    else:
        return "Low"


def evidence_strength(search, reviews, competitors):

    score = 0

    if search:
        score += 1

    if reviews:
        score += 1

    if competitors:
        score += 1

    if score == 3:
        return "High"

    elif score == 2:
        return "Medium"

    else:
        return "Low"


# --------------------------------
# ANALYSIS
# --------------------------------

if st.button("Analyze Signal"):

    if not website or not signal:

        st.warning("Please provide a website and signal.")

    else:

        st.info(
            "Running growth signal analysis.\n\n"
            "This may take around **10–15 seconds** while market signals, "
            "website positioning and customer reviews are analysed.\n\n"
            "The full report will appear once analysis is complete."
        )

        with st.spinner("Analyzing growth signals..."):

            website_text = scrape_website(website)

            comp1_text = scrape_website(comp1)
            comp2_text = scrape_website(comp2)

            domain = website.replace("https://","").replace("http://","").split("/")[0]

            search_signals = get_search_signals(domain)

            reviews = scrape_reviews(review_page)

            sig_strength = signal_strength(metric_change)

            ev_strength = evidence_strength(
                search_signals,
                reviews,
                comp1 or comp2
            )

            prompt = f"""
You are helping a growth marketer diagnose a performance signal.

Observed signal:
{signal}

Metric movement:
{metric_change}

Channel:
{channel}

Timeline:
{timeline}

Industry:
{industry}

Signal strength:
{sig_strength}

Evidence strength:
{ev_strength}

Company website text:
{website_text}

Competitor text:
{comp1_text}
{comp2_text}

Search signals:
{search_signals}

Customer reviews:
{reviews}

IMPORTANT RULES

• Do NOT invent competitor launches or market events.
• Website scraping is incomplete — treat as weak evidence.
• Always interpret the metric pattern first.

OUTPUT STRUCTURE

### Signal interpretation
Explain what the metric pattern suggests.

### Evidence signals detected
List signals detected from search demand, reviews, competitor messaging or website positioning.

### Hypotheses
Provide 3 hypotheses with:

Hypothesis  
Evidence  
Confidence

### External investigation
Where to investigate further.

### Internal validation
3 internal metrics to check.

### Experiments
3 experiments with:

Hypothesis  
Change to test  
Success metric
"""

            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role":"user","content":prompt}]
            )

            result = response.choices[0].message.content

        st.success("Analysis complete.")

        st.markdown("### 📊 Growth Diagnosis Scorecard")

        col1,col2,col3 = st.columns(3)

        with col1:
            st.metric("Signal strength", sig_strength)

        with col2:
            st.metric("Evidence strength", ev_strength)

        with col3:

            if sig_strength == "High" and ev_strength == "High":
                confidence = "High"
            elif sig_strength == "Low" and ev_strength == "Low":
                confidence = "Low"
            else:
                confidence = "Medium"

            st.metric("Diagnosis confidence", confidence)

        st.divider()

        st.markdown("### 🔎 Market search signals")

        if search_signals:
            for s in search_signals:
                st.write("•", s)
        else:
            st.write("Search demand signals inconclusive.")

        st.divider()

        st.markdown("## Signal Analysis")

        st.markdown(result)

        st.divider()

        with st.expander("Copy analysis"):
            st.code(result)

        st.download_button(
            label="Download insights",
            data=result,
            file_name="growth_signal_analysis.txt"
        )

st.divider()

st.caption("""
This tool surfaces possible explanations and experiment ideas based on
signals and publicly available information.

It does not replace internal analysis or experimentation.
Use it as directional guidance.
""")