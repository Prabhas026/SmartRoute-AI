
import streamlit as st
import requests
import pandas as pd
import json

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="SmartRoute AI - LLMOps",
    page_icon="🤖",
    layout="wide"
)

API_URL = "http://127.0.0.1:8001"

# ==========================================
# DASHBOARD TITLE
# ==========================================

st.title("🤖 SmartRoute AI")
st.subheader("LLMOps Monitoring Dashboard")

st.markdown(
    "Monitor API requests, intelligent model routing, "
    "token usage, costs, caching, and AI response quality."
)

st.divider()


# ==========================================
# FETCH API DATA
# ==========================================

def fetch_data(endpoint):

    try:
        response = requests.get(
            f"{API_URL}/{endpoint}",
            timeout=10
        )

        response.raise_for_status()
        return response.json()

    except requests.exceptions.RequestException as error:
        st.error(f"Could not connect to backend: {error}")
        return None


# ==========================================
# FETCH STATISTICS
# ==========================================

stats = fetch_data("stats")
evaluation_stats = fetch_data("evaluation-stats")
cache_stats = fetch_data("cache-stats")


# ==========================================
# REQUEST MONITORING
# ==========================================

if stats and evaluation_stats:

    st.header("📊 Request Monitoring")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Requests",
        stats.get("total_requests", 0)
    )

    col2.metric(
        "Successful Requests",
        stats.get("successful_requests", 0)
    )

    col3.metric(
        "Failed Requests",
        stats.get("failed_requests", 0)
    )

    col4.metric(
        "Success Rate",
        f'{stats.get("success_rate", 0)}%'
    )

    st.divider()

    # ======================================
    # TOKEN USAGE AND COST MONITORING
    # ======================================

    st.header("💰 Token Usage & Cost Monitoring")

    st.subheader("Generation Token Usage")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Generation Input Tokens",
        f'{stats.get("total_input_tokens", 0):,}'
    )

    col2.metric(
        "Generation Output Tokens",
        f'{stats.get("total_output_tokens", 0):,}'
    )

    col3.metric(
        "Total Generation Tokens",
        f'{stats.get("total_input_tokens", 0) + stats.get("total_output_tokens", 0):,}'
    )

    st.subheader("AI Evaluation Token Usage")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Evaluation Input Tokens",
        f'{stats.get("total_evaluation_input_tokens", 0):,}'
    )

    col2.metric(
        "Evaluation Output Tokens",
        f'{stats.get("total_evaluation_output_tokens", 0):,}'
    )

    col3.metric(
        "Total Evaluation Tokens",
        f'{stats.get("total_evaluation_input_tokens", 0) + stats.get("total_evaluation_output_tokens", 0):,}'
    )

    st.subheader("Cost Breakdown")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Generation Cost",
        f'${stats.get("total_generation_cost_usd", 0):.8f}'
    )

    col2.metric(
        "Evaluation Cost",
        f'${stats.get("total_evaluation_cost_usd", 0):.8f}'
    )

    col3.metric(
        "Total Estimated Cost",
        f'${stats.get("total_cost_usd", 0):.8f}'
    )

    st.metric(
        "Combined Token Usage",
        f'{stats.get("total_tokens", 0):,}'
    )

    st.caption(
        "Costs are estimates based on the pricing configured in the backend. "
        "Verify provider pricing before using these figures as actual billing."
    )

    st.divider()

    # ======================================
    # PERFORMANCE MONITORING
    # ======================================

    st.header("⚡ Performance Monitoring")

    col1, col2 = st.columns(2)

    col1.metric(
        "Average Latency",
        f'{stats.get("average_latency_seconds", 0)} seconds'
    )

    col2.metric(
        "Failure Rate",
        f'{stats.get("failure_rate", 0)}%'
    )

    st.divider()

    # ======================================
    # CACHE PERFORMANCE
    # ======================================

    st.header("🗄️ Cache Performance Monitoring")

    if cache_stats:

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Cache Requests",
            cache_stats.get("total_requests", 0)
        )

        col2.metric(
            "Cache Hits",
            cache_stats.get("cache_hits", 0)
        )

        col3.metric(
            "Cache Misses",
            cache_stats.get("cache_misses", 0)
        )

        col4.metric(
            "Cache Hit Rate",
            f'{cache_stats.get("cache_hit_rate", 0)}%'
        )

        st.metric(
            "Cached Responses Stored",
            cache_stats.get("cached_responses", 0)
        )

        hit_count = cache_stats.get("cache_hits", 0)
        miss_count = cache_stats.get("cache_misses", 0)

        cache_chart_data = pd.DataFrame({
            "Request Type": ["Cache Hits", "Cache Misses"],
            "Count": [hit_count, miss_count]
        })

        st.subheader("Cache Hits vs Cache Misses")

        st.bar_chart(
            cache_chart_data.set_index("Request Type")
        )

    else:
        st.warning("Cache statistics are unavailable.")

    st.divider()

    # ======================================
    # AI RESPONSE EVALUATION
    # ======================================

    st.header("🧠 AI Response Evaluation")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Evaluations",
        evaluation_stats.get("total_evaluations", 0)
    )

    col2.metric(
        "Average Relevance",
        f'{evaluation_stats.get("average_relevance", 0)}%'
    )

    col3.metric(
        "Average Completeness",
        f'{evaluation_stats.get("average_completeness", 0)}%'
    )

    col4.metric(
        "Average Quality",
        f'{evaluation_stats.get("average_quality", 0)}%'
    )

    st.divider()

    # ======================================
    # MODEL USAGE AND PERFORMANCE COMPARISON
    # ======================================

    st.header("🤖 Model Usage Statistics")

    model_data = evaluation_stats.get(
        "model_statistics",
        []
    )

    if model_data:

        model_df = pd.DataFrame(model_data)

        st.subheader("Model Performance Overview")

        st.dataframe(
            model_df,
            use_container_width=True,
            hide_index=True
        )

        # 1. Evaluations by model

        st.subheader("1. Evaluations by Model")

        if "evaluation_count" in model_df.columns:

            chart_data = model_df.set_index("model")[
                "evaluation_count"
            ]

            st.bar_chart(chart_data)

        # 2. Average quality comparison

        st.subheader("2. Average Quality Comparison")

        if "average_quality" in model_df.columns:

            quality_data = model_df.set_index("model")[
                "average_quality"
            ]

            st.bar_chart(quality_data)

        # 3. Average latency comparison

        st.subheader("3. Average Latency Comparison")

        if "average_latency" in model_df.columns:

            latency_data = model_df.set_index("model")[
                "average_latency"
            ]

            st.bar_chart(latency_data)

        # 4. Token usage comparison

        st.subheader("4. Token Usage Comparison")

        token_columns = [
            "total_input_tokens",
            "total_output_tokens",
            "total_evaluation_input_tokens",
            "total_evaluation_output_tokens"
        ]

        if all(
            column in model_df.columns
            for column in token_columns
        ):

            token_data = model_df.set_index("model")[
                token_columns
            ]

            token_data = token_data.rename(columns={
                "total_input_tokens": "Generation Input",
                "total_output_tokens": "Generation Output",
                "total_evaluation_input_tokens": "Evaluation Input",
                "total_evaluation_output_tokens": "Evaluation Output"
            })

            st.bar_chart(token_data)

        # 5. Cost comparison

        st.subheader("5. Cost Comparison by Model")

        cost_columns = [
            "total_generation_cost",
            "total_evaluation_cost",
            "total_cost"
        ]

        if all(
            column in model_df.columns
            for column in cost_columns
        ):

            cost_data = model_df.set_index("model")[
                cost_columns
            ]

            cost_data = cost_data.rename(columns={
                "total_generation_cost": "Generation Cost",
                "total_evaluation_cost": "Evaluation Cost",
                "total_cost": "Total Cost"
            })

            st.bar_chart(cost_data)

            st.caption(
                "Estimated costs use the configured backend pricing."
            )

    else:

        st.info("No model statistics available yet.")

    st.divider()

    # ======================================
    # BENCHMARK RESULTS
    # ======================================

    st.header("📈 Benchmark Results")

    try:

        with open(
            "backend/evaluation_report.json",
            "r",
            encoding="utf-8"
        ) as file:

            report = json.load(file)

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Benchmark Tests",
            report.get("total_tests", 0)
        )

        col2.metric(
            "Benchmark Quality",
            f'{report.get("average_quality", 0)}%'
        )

        col3.metric(
            "Benchmark Latency",
            f'{report.get("average_latency", 0)} seconds'
        )

    except FileNotFoundError:

        st.info(
            "Benchmark report not found. "
            "Run run_evaluation.py first."
        )

    st.divider()

    # ======================================
    # REFRESH DASHBOARD
    # ======================================

    if st.button("🔄 Refresh Dashboard"):

        st.rerun()

    st.caption(
        "SmartRoute AI | Intelligent LLM Gateway and LLMOps"
    )

else:

    st.warning(
        "Dashboard data is unavailable. "
        "Make sure FastAPI is running on port 8001."
    )


# ==========================================
# REQUEST HISTORY
# ==========================================

st.divider()

st.header("📜 Request History")

history_data = fetch_data("request-history")

if history_data and history_data.get("requests"):

    history_df = pd.DataFrame(history_data["requests"])

    history_df = history_df.rename(columns={
        "id": "Request ID",
        "user_prompt": "Prompt",
        "selected_model": "Selected Model",
        "input_tokens": "Generation Input Tokens",
        "output_tokens": "Generation Output Tokens",
        "evaluation_input_tokens": "Evaluation Input Tokens",
        "evaluation_output_tokens": "Evaluation Output Tokens",
        "latency": "Latency (seconds)",
        "estimated_cost": "Generation Cost ($)",
        "evaluation_cost": "Evaluation Cost ($)",
        "total_cost": "Total Cost ($)",
        "status": "Status",
        "created_at": "Created At",
        "cache_hit": "Cache Hit"
    })

    if "Cache Hit" in history_df.columns:

        history_df["Cache Hit"] = history_df[
            "Cache Hit"
        ].map({
            1: "Yes",
            0: "No"
        })

    st.dataframe(
        history_df,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        f'Total requests displayed: {history_data["total_returned"]}'
    )

else:

    st.info("No request history available yet.")
