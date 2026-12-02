import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import anthropic
import os

st.set_page_config(page_title="Institutional Financial Dashboard", layout="wide")
st.title("🏛️ Institutional Financial & Portfolio Dashboard")

# --- API KEY MANAGEMENT ---
# Pulls keys securely from Streamlit Environment Secrets
FMP_API_KEY = st.secrets.get("FMP_API_KEY", os.getenv("FMP_API_KEY", ""))
TIINGO_API_KEY = st.secrets.get("TIINGO_API_KEY", os.getenv("TIINGO_API_KEY", ""))
ANTHROPIC_API_KEY = st.secrets.get("ANTHROPIC_API_KEY", os.getenv("ANTHROPIC_API_KEY", ""))

# Sidebar configuration
with st.sidebar:
    st.header("🔑 Verified Data Feeds")
    st.caption("Data Sources: SEC Edgar Filings (FMP), Tier-1 Press Feeds (Tiingo), Claude 3.5 Sonnet (Anthropic)")
    
    # Fallback manual inputs if secrets are missing
    fmp_key = st.text_input("FMP API Key", value=FMP_API_KEY, type="password")
    tiingo_key = st.text_input("Tiingo API Key", value=TIINGO_API_KEY, type="password")
    claude_key = st.text_input("Anthropic API Key", value=ANTHROPIC_API_KEY, type="password")

client = anthropic.Anthropic(api_key=claude_key) if claude_key else None

tabs = st.tabs(["💵 Paycheck Budget Planner", "🏛️ SEC Filings & Market Analysis"])

# ==========================================
# TAB 1: PAYCHECK BUDGET PLANNER
# ==========================================
with tabs[0]:
    st.header("Paycheck Allocation & Capital Planner")
    
    col1, col2 = st.columns(2)
    with col1:
        paycheck = st.number_input("Net Income per Paycheck ($)", value=4000.0, step=100.0)
        pay_freq = st.selectbox("Frequency", ["Bi-weekly", "Monthly", "Weekly"])
        housing = st.number_input("Housing & Utilities ($)", value=1400.0, step=50.0)
        debt = st.number_input("Debt Payments ($)", value=300.0, step=25.0)
        savings = st.number_input("Target Savings / Investing ($)", value=1000.0, step=50.0)
    
    with col2:
        discretionary = max(0.0, paycheck - housing - debt - savings)
        st.metric("Discretionary Cash Left", f"${discretionary:,.2f}")
        
        df_budget = pd.DataFrame({
            "Category": ["Housing & Bills", "Debt Obligations", "Investments/Savings", "Discretionary Cash"],
            "Amount": [housing, debt, savings, discretionary]
        })
        fig_pie = px.pie(df_budget, values="Amount", names="Category", title="Paycheck Capital Allocation")
        st.plotly_chart(fig_pie, use_container_width=True)

    if st.button("🤖 Analyze Budget Allocation with Claude"):
        if not client:
            st.error("Please enter an Anthropic API Key in the sidebar or Secrets.")
        else:
            budget_prompt = f"""
            Act as a Certified Financial Planner (CFP). Analyze this paycheck plan using conservative 50/30/20 guidelines:
            - Net Paycheck Income: ${paycheck} ({pay_freq})
            - Fixed Housing/Utilities: ${housing}
            - Debt Service: ${debt}
            - Targeted Savings/Investments: ${savings}
            - Flexible Discretionary Cash: ${discretionary}

            Provide:
            1. Risk evaluation of fixed debt-to-income and savings rates.
            2. Recommended capital distribution between emergency liquidity reserves vs growth index funds.
            3. Actionable strategy to prevent discretionary budget leakage.
            """
            res = client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=600,
                messages=[{"role": "user", "content": budget_prompt}]
            )
            st.info(res.content[0].text)

# ==========================================
# TAB 2: AUDITED SEC FILINGS & MARKET DATA
# ==========================================
with tabs[1]:
    st.header("High-Trust SEC Filings & Verified News Stream")
    ticker = st.text_input("Enter Ticker Symbol for Audit", "AAPL").upper()

    if ticker and fmp_key and tiingo_key:
        col_a, col_b = st.columns(2)
        
        # 1. Fetch SEC Income Statement (FMP)
        fmp_income_url = f"https://financialmodelingprep.com/api/v3/income-statement/{ticker}?limit=4&apikey={fmp_key}"
        income_res = requests.get(fmp_income_url).json()

        # 2. Fetch Price History & Tier-1 News (Tiingo)
        price_url = f"https://api.tiingo.com/tiingo/daily/{ticker}/prices?startDate=2024-01-01&token={tiingo_key}"
        price_res = requests.get(price_url).json()
        
        news_url = f"https://api.tiingo.com/tiingo/news?tickers={ticker}&limit=5&token={tiingo_key}"
        news_res = requests.get(news_url).json()

        # Render Price Chart
        if isinstance(price_res, list) and len(price_res) > 0:
            df_prices = pd.DataFrame(price_res)
            fig_stock = go.Figure()
            fig_stock.add_trace(go.Scatter(x=df_prices['date'], y=df_prices['close'], mode='lines', name=ticker))
            fig_stock.update_layout(title=f"{ticker} Historical Close Price (Tiingo Market Data)")
            st.plotly_chart(fig_stock, use_container_width=True)

        # Render SEC Income Statement Table
        if isinstance(income_res, list) and len(income_res) > 0:
            st.subheader("Audited SEC Income Statement (Last 4 Reported Periods)")
            df_sec = pd.DataFrame(income_res)[['date', 'revenue', 'grossProfit', 'netIncome', 'eps']]
            st.dataframe(df_sec, use_container_width=True)

            # Render Verified News Stream
            st.subheader("Verified Press Headlines")
            news_summary = ""
            if isinstance(news_res, list):
                for item in news_res:
                    st.markdown(f"- **[{item.get('source', 'Press')}]** [{item.get('title')}]({item.get('url')})")
                    news_summary += f"Source: {item.get('source')} | Title: {item.get('title')} | Summary: {item.get('description')}\n"

            # 3. Trigger High-Trust Institutional Audit
            st.divider()
            if st.button(f"🏛️ Run Institutional Audit on {ticker} with Claude"):
                if not client:
                    st.error("Missing Anthropic API Key.")
                else:
                    audit_prompt = f"""
                    You are a Senior Institutional Equity Research Analyst.
                    Perform a strict, fact-based audit of stock ticker '{ticker}' using ONLY the audited SEC statement data and primary news feeds below.

                    AUDITED SEC INCOME STATEMENT DATA:
                    {df_sec.to_string()}

                    VERIFIED PRESS STREAM:
                    {news_summary}

                    STRICT AUDIT RULES:
                    1. Evaluate revenue trajectory and net margin stability across the reported periods.
                    2. Analyze recent company updates based purely on verified press snippets.
                    3. Highlight fundamental headwinds, debt risks, or operational concerns.
                    4. Strictly forbid speculation, social media rumors, or external assumptions. Base 100% of insights on the provided SEC data.
                    """
                    
                    analysis = client.messages.create(
                        model="claude-3-5-sonnet-20241022",
                        max_tokens=800,
                        messages=[{"role": "user", "content": audit_prompt}]
                    )
                    st.markdown("### 📋 Institutional Equity Research Report")
                    st.markdown(analysis.content[0].text)
        else:
            st.warning("Invalid ticker or FMP API Key limit reached.")
    elif not fmp_key or not tiingo_key:
        st.warning("Please supply FMP and Tiingo API keys in the sidebar to activate SEC market feeds.")
