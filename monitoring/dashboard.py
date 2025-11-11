"""
Admin Performance Dashboard (LEGACY - DEPRECATED)

⚠️ WARNING: This dashboard is deprecated.

For new deployments, use `analytics/dashboard.py` which provides:
- Better database integration (PostgreSQL)
- More comprehensive analytics
- A/B testing support
- Advanced visualizations

This file is maintained only for backwards compatibility with SQLite-based deployments.

Streamlit dashboard for monitoring RAGenius performance, costs, and analytics.
"""
import warnings
import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
import plotly.express as px
import plotly.graph_objects as go
from monitoring.performance_tracker import get_tracker
from monitoring.metrics_collector import get_collector

# Show deprecation warning
warnings.warn(
    "monitoring.dashboard is deprecated. Use analytics.dashboard instead.",
    DeprecationWarning,
    stacklevel=2
)

# Page config
st.set_page_config(
    page_title="RAGenius Admin Dashboard (Legacy)",
    page_icon="📊",
    layout="wide"
)

# Add warning banner
st.warning("⚠️ You are using the LEGACY dashboard. For better features, use `streamlit run analytics/dashboard.py`")

# Initialize trackers
tracker = get_tracker()
collector = get_collector()


def load_performance_data(hours: int = 24) -> pd.DataFrame:
    """Load performance metrics from database"""
    db_path = Path("monitoring/metrics.db")
    if not db_path.exists():
        return pd.DataFrame()
    
    with sqlite3.connect(db_path) as conn:
        query = f"""
            SELECT * FROM performance_metrics
            WHERE timestamp > datetime('now', '-{hours} hours')
            ORDER BY timestamp DESC
        """
        df = pd.read_sql_query(query, conn)
        if not df.empty:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df


def load_query_data(hours: int = 24) -> pd.DataFrame:
    """Load query pattern data"""
    db_path = Path("monitoring/metrics.db")
    if not db_path.exists():
        return pd.DataFrame()
    
    with sqlite3.connect(db_path) as conn:
        query = f"""
            SELECT * FROM query_patterns
            WHERE timestamp > datetime('now', '-{hours} hours')
            ORDER BY timestamp DESC
        """
        df = pd.read_sql_query(query, conn)
        if not df.empty:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df


def load_api_calls(hours: int = 24) -> pd.DataFrame:
    """Load API call data"""
    db_path = Path("monitoring/metrics.db")
    if not db_path.exists():
        return pd.DataFrame()
    
    with sqlite3.connect(db_path) as conn:
        query = f"""
            SELECT * FROM api_calls
            WHERE timestamp > datetime('now', '-{hours} hours')
            ORDER BY timestamp DESC
        """
        df = pd.read_sql_query(query, conn)
        if not df.empty:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df


# Dashboard title
st.title("📊 RAGenius Performance Dashboard")

# Sidebar filters
st.sidebar.header("Filters")
time_range = st.sidebar.selectbox(
    "Time Range",
    ["Last Hour", "Last 6 Hours", "Last 24 Hours", "Last 7 Days", "Last 30 Days"],
    index=2
)

# Convert time range to hours
hours_map = {
    "Last Hour": 1,
    "Last 6 Hours": 6,
    "Last 24 Hours": 24,
    "Last 7 Days": 168,
    "Last 30 Days": 720
}
hours = hours_map[time_range]

# Load data
perf_df = load_performance_data(hours)
query_df = load_query_data(hours)
api_df = load_api_calls(hours)

# Summary metrics
st.header("📈 Key Metrics")
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    if not perf_df.empty:
        total_ops = len(perf_df)
        st.metric("Total Operations", f"{total_ops:,}")
    else:
        st.metric("Total Operations", "0")

with col2:
    if not perf_df.empty:
        avg_duration = perf_df['duration_ms'].mean()
        st.metric("Avg Response Time", f"{avg_duration:.0f} ms")
    else:
        st.metric("Avg Response Time", "N/A")

with col3:
    if not perf_df.empty:
        error_rate = (1 - perf_df['success'].mean()) * 100
        st.metric("Error Rate", f"{error_rate:.1f}%")
    else:
        st.metric("Error Rate", "0%")

with col4:
    if not api_df.empty and 'cost_usd' in api_df.columns:
        total_cost = api_df['cost_usd'].sum()
        st.metric("Total Cost", f"${total_cost:.4f}")
    else:
        st.metric("Total Cost", "$0.00")

with col5:
    if not query_df.empty:
        total_queries = len(query_df)
        st.metric("Total Queries", f"{total_queries:,}")
    else:
        st.metric("Total Queries", "0")

# Response time chart
st.header("⏱️ Response Time Trends")

if not perf_df.empty:
    # Time series of response times
    fig = px.line(
        perf_df,
        x='timestamp',
        y='duration_ms',
        color='operation_type',
        title=f"Response Times - {time_range}",
        labels={'duration_ms': 'Duration (ms)', 'timestamp': 'Time'}
    )
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)
    
    # Response time distribution by operation type
    col1, col2 = st.columns(2)
    
    with col1:
        fig = px.box(
            perf_df,
            x='operation_type',
            y='duration_ms',
            title="Response Time Distribution by Operation",
            labels={'duration_ms': 'Duration (ms)', 'operation_type': 'Operation Type'}
        )
        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Average response time by operation
        avg_by_op = perf_df.groupby('operation_type')['duration_ms'].mean().reset_index()
        fig = px.bar(
            avg_by_op,
            x='operation_type',
            y='duration_ms',
            title="Average Response Time by Operation",
            labels={'duration_ms': 'Avg Duration (ms)', 'operation_type': 'Operation Type'}
        )
        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No performance data available for the selected time range.")

# Memory and CPU usage
st.header("💾 Resource Usage")

if not perf_df.empty and 'memory_delta_mb' in perf_df.columns:
    col1, col2 = st.columns(2)
    
    with col1:
        fig = px.line(
            perf_df,
            x='timestamp',
            y='memory_delta_mb',
            color='operation_type',
            title="Memory Usage Delta",
            labels={'memory_delta_mb': 'Memory Delta (MB)', 'timestamp': 'Time'}
        )
        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        if 'cpu_percent' in perf_df.columns:
            fig = px.line(
                perf_df,
                x='timestamp',
                y='cpu_percent',
                color='operation_type',
                title="CPU Usage",
                labels={'cpu_percent': 'CPU %', 'timestamp': 'Time'}
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No resource usage data available.")

# Query patterns
st.header("🔍 Query Analytics")

if not query_df.empty:
    col1, col2 = st.columns(2)
    
    with col1:
        # Most common queries
        st.subheader("Most Common Queries")
        common_queries = collector.get_most_common_queries(limit=10, hours=hours)
        if common_queries:
            queries_df = pd.DataFrame(common_queries)
            st.dataframe(
                queries_df[['question', 'count', 'avg_response_time']],
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No query data available.")
    
    with col2:
        # Query response time distribution
        st.subheader("Response Time Distribution")
        if 'response_time_ms' in query_df.columns:
            fig = px.histogram(
                query_df,
                x='response_time_ms',
                nbins=30,
                title="Query Response Time Distribution",
                labels={'response_time_ms': 'Response Time (ms)'}
            )
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No query data available for the selected time range.")

# Cost tracking
st.header("💰 Cost Analysis")

if not api_df.empty and 'cost_usd' in api_df.columns:
    col1, col2 = st.columns(2)
    
    with col1:
        # Cost over time
        if api_df['cost_usd'].sum() > 0:
            fig = px.line(
                api_df,
                x='timestamp',
                y='cost_usd',
                color='operation',
                title="Cost Trend",
                labels={'cost_usd': 'Cost (USD)', 'timestamp': 'Time'}
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No cost data recorded yet.")
    
    with col2:
        # Cost by operation type
        cost_by_op = api_df.groupby('operation')['cost_usd'].sum().reset_index()
        if cost_by_op['cost_usd'].sum() > 0:
            fig = px.pie(
                cost_by_op,
                values='cost_usd',
                names='operation',
                title="Cost Distribution by Operation"
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No cost data recorded yet.")
    
    # Token usage
    if 'tokens_used' in api_df.columns:
        st.subheader("Token Usage")
        token_by_model = api_df.groupby('model').agg({
            'tokens_used': 'sum',
            'cost_usd': 'sum'
        }).reset_index()
        
        if not token_by_model.empty:
            fig = px.bar(
                token_by_model,
                x='model',
                y='tokens_used',
                title="Token Usage by Model",
                labels={'tokens_used': 'Tokens', 'model': 'Model'}
            )
            st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No cost data available. Enable cost tracking in your API calls.")

# Error tracking
st.header("⚠️ Error Analysis")

if not perf_df.empty:
    errors_df = perf_df[perf_df['success'] == False]
    
    if not errors_df.empty:
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("Total Errors", len(errors_df))
            error_rate = (len(errors_df) / len(perf_df)) * 100
            st.metric("Error Rate", f"{error_rate:.1f}%")
        
        with col2:
            # Errors by operation type
            errors_by_type = errors_df['operation_type'].value_counts().reset_index()
            errors_by_type.columns = ['operation_type', 'count']
            
            fig = px.bar(
                errors_by_type,
                x='operation_type',
                y='count',
                title="Errors by Operation Type",
                labels={'count': 'Error Count', 'operation_type': 'Operation Type'}
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Recent errors
        st.subheader("Recent Errors")
        recent_errors = errors_df[['timestamp', 'operation_type', 'operation_name', 'error_message']].head(10)
        st.dataframe(recent_errors, use_container_width=True, hide_index=True)
    else:
        st.success("No errors in the selected time range! 🎉")
else:
    st.info("No error data available.")

# User analytics
st.header("👥 User Analytics")

if not perf_df.empty and 'username' in perf_df.columns:
    # Filter out null usernames
    user_df = perf_df[perf_df['username'].notna()]
    
    if not user_df.empty:
        col1, col2 = st.columns(2)
        
        with col1:
            # Operations by user
            ops_by_user = user_df['username'].value_counts().reset_index()
            ops_by_user.columns = ['username', 'operations']
            
            fig = px.bar(
                ops_by_user.head(10),
                x='username',
                y='operations',
                title="Top Users by Activity",
                labels={'operations': 'Operations', 'username': 'Username'}
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # User statistics table
            st.subheader("User Statistics")
            user_stats = []
            for username in user_df['username'].unique()[:10]:
                stats = collector.get_user_statistics(username, hours=hours)
                user_stats.append(stats)
            
            if user_stats:
                user_stats_df = pd.DataFrame(user_stats)
                st.dataframe(user_stats_df, use_container_width=True, hide_index=True)
    else:
        st.info("No user activity data available.")
else:
    st.info("User tracking not enabled or no data available.")

# System health
st.header("🏥 System Health")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Database Status", "✅ Connected")

with col2:
    if not perf_df.empty:
        recent_ops = perf_df[perf_df['timestamp'] > (datetime.now() - timedelta(minutes=5))]
        if len(recent_ops) > 0:
            st.metric("System Status", "🟢 Active")
        else:
            st.metric("System Status", "🟡 Idle")
    else:
        st.metric("System Status", "⚪ No Data")

with col3:
    if not perf_df.empty:
        recent_errors = perf_df[
            (perf_df['success'] == False) & 
            (perf_df['timestamp'] > (datetime.now() - timedelta(minutes=5)))
        ]
        if len(recent_errors) > 0:
            st.metric("Health", "🔴 Errors Detected")
        else:
            st.metric("Health", "🟢 Healthy")
    else:
        st.metric("Health", "⚪ Unknown")

# Footer
st.markdown("---")
st.caption("RAGenius Performance Dashboard | Data refreshes on page reload")
