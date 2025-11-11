"""
Admin Analytics Dashboard

Streamlit dashboard for comprehensive analytics.
"""
import streamlit as st
from datetime import datetime, timedelta
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.database import DatabaseManager
from analytics.metrics import MetricsCollector
from analytics.visualizations import AnalyticsVisualizer
from analytics.reports import ReportGenerator
from analytics.ab_testing import ABTestManager


def main():
    st.set_page_config(
        page_title="RAGenius Analytics",
        page_icon="📊",
        layout="wide"
    )
    
    st.title("📊 RAGenius Admin Analytics Dashboard")
    
    # Initialize database and metrics
    try:
        db = DatabaseManager()
        metrics = MetricsCollector(db)
        visualizer = AnalyticsVisualizer(metrics)
        reports = ReportGenerator(metrics)
        ab_manager = ABTestManager(db)
    except Exception as e:
        st.error(f"Failed to initialize analytics: {e}")
        return
    
    # Sidebar
    st.sidebar.title("Analytics Options")
    
    # Date range selector
    date_range = st.sidebar.selectbox(
        "Time Period",
        ["Last 7 Days", "Last 30 Days", "Last 90 Days", "Custom"]
    )
    
    days_map = {
        "Last 7 Days": 7,
        "Last 30 Days": 30,
        "Last 90 Days": 90
    }
    
    if date_range == "Custom":
        start_date = st.sidebar.date_input("Start Date", datetime.now() - timedelta(days=30))
        end_date = st.sidebar.date_input("End Date", datetime.now())
        days = (end_date - start_date).days
    else:
        days = days_map[date_range]
    
    # Navigation
    page = st.sidebar.radio(
        "Navigate",
        ["Overview", "User Metrics", "Query Analytics", "Document Stats", 
         "Cost Analysis", "Feedback", "A/B Tests", "Reports"]
    )
    
    # Overview Page
    if page == "Overview":
        show_overview(metrics, visualizer, days)
    
    # User Metrics Page
    elif page == "User Metrics":
        show_user_metrics(metrics, visualizer, days)
    
    # Query Analytics Page
    elif page == "Query Analytics":
        show_query_analytics(metrics, visualizer, days)
    
    # Document Stats Page
    elif page == "Document Stats":
        show_document_stats(metrics, visualizer, days)
    
    # Cost Analysis Page
    elif page == "Cost Analysis":
        show_cost_analysis(metrics, visualizer, days)
    
    # Feedback Page
    elif page == "Feedback":
        show_feedback_analysis(metrics, visualizer, days)
    
    # A/B Tests Page
    elif page == "A/B Tests":
        show_ab_tests(ab_manager)
    
    # Reports Page
    elif page == "Reports":
        show_reports(reports, metrics)


def show_overview(metrics, visualizer, days):
    """Show overview dashboard"""
    st.header("📈 System Overview")
    
    # Collect all metrics
    all_metrics = metrics.collect_all_metrics(days)
    
    # Key metrics cards
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Daily Active Users",
            all_metrics['users']['daily_active'],
            help="Users active today"
        )
    
    with col2:
        st.metric(
            "Total Queries",
            all_metrics['queries']['total_queries'],
            help=f"Queries in last {days} days"
        )
    
    with col3:
        st.metric(
            "Total Documents",
            all_metrics['documents']['total_documents'],
            help=f"Documents uploaded in last {days} days"
        )
    
    with col4:
        st.metric(
            "Total Cost",
            f"${all_metrics['costs']['total_cost_usd']:.2f}",
            help=f"API costs in last {days} days"
        )
    
    st.divider()
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("User Engagement")
        fig = visualizer.create_user_engagement_chart(days)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Query Success Rate")
        fig = visualizer.create_query_success_chart(days)
        st.plotly_chart(fig, use_container_width=True)
    
    st.divider()
    
    # Popular content
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Top Queries")
        popular_queries = all_metrics['popular_queries']
        for i, query in enumerate(popular_queries[:5], 1):
            st.write(f"{i}. **{query['query']}** ({query['count']} times)")
    
    with col2:
        st.subheader("Popular Document Types")
        doc_types = all_metrics['popular_document_types']
        for i, doc in enumerate(doc_types[:5], 1):
            st.write(f"{i}. **{doc['file_type']}** ({doc['count']} files)")


def show_user_metrics(metrics, visualizer, days):
    """Show user metrics"""
    st.header("👥 User Metrics")
    
    # Key metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        dau = metrics.user_metrics.get_daily_active_users()
        st.metric("Daily Active Users", dau)
    
    with col2:
        mau = metrics.user_metrics.get_monthly_active_users(
            datetime.now().year,
            datetime.now().month
        )
        st.metric("Monthly Active Users", mau)
    
    with col3:
        avg_duration = metrics.user_metrics.get_average_session_duration(days=days)
        st.metric("Avg Session Duration", f"{avg_duration:.1f} min")
    
    st.divider()
    
    # Engagement chart
    st.subheader("User Engagement Trend")
    fig = visualizer.create_user_engagement_chart(days)
    st.plotly_chart(fig, use_container_width=True)
    
    st.divider()
    
    # User retention heatmap
    st.subheader("User Retention Cohort Analysis")
    fig = visualizer.create_retention_heatmap(weeks=12)
    st.plotly_chart(fig, use_container_width=True)
    
    st.divider()
    
    # Top users
    st.subheader("Most Engaged Users")
    
    with metrics.db.get_session() as session:
        from database.models import User
        
        users = session.query(User).limit(10).all()
        
        for user in users:
            engagement = metrics.user_metrics.get_user_engagement_score(user.id)
            
            with st.expander(f"{user.username} - Score: {engagement.get('engagement_score', 0):.1f}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Queries", engagement.get('query_count', 0))
                
                with col2:
                    st.metric("Documents", engagement.get('document_count', 0))
                
                with col3:
                    st.metric("Feedback Given", engagement.get('feedback_count', 0))


def show_query_analytics(metrics, visualizer, days):
    """Show query analytics"""
    st.header("🔍 Query Analytics")
    
    stats = metrics.query_metrics.get_query_statistics(days)
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Queries", stats['total_queries'])
    
    with col2:
        st.metric("Success Rate", f"{stats['success_rate']:.1f}%")
    
    with col3:
        st.metric("Avg Response Time", f"{stats['average_response_time_ms']:.0f} ms")
    
    with col4:
        st.metric("Feedback Rate", f"{stats['feedback_rate']:.1f}%")
    
    st.divider()
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Query Complexity")
        fig = visualizer.create_complexity_analysis_chart(days)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Response Time Distribution")
        fig = visualizer.create_response_time_chart(days)
        st.plotly_chart(fig, use_container_width=True)
    
    st.divider()
    
    # Popular queries
    st.subheader("Most Popular Queries")
    popular = metrics.query_metrics.get_popular_queries(limit=20)
    
    import pandas as pd
    df = pd.DataFrame(popular)
    st.dataframe(df, use_container_width=True)


def show_document_stats(metrics, visualizer, days):
    """Show document statistics"""
    st.header("📄 Document Statistics")
    
    doc_stats = metrics.document_metrics.get_document_statistics(days)
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Documents", doc_stats['total_documents'])
    
    with col2:
        st.metric("Total Size", f"{doc_stats['total_size_mb']:.1f} MB")
    
    with col3:
        st.metric("Avg Chunks/Doc", f"{doc_stats['average_chunks_per_document']:.1f}")
    
    with col4:
        success_rate = metrics.document_metrics.get_processing_success_rate(days)
        st.metric("Success Rate", f"{success_rate:.1f}%")
    
    st.divider()
    
    # Document types chart
    st.subheader("Document Type Distribution")
    fig = visualizer.create_document_types_chart()
    st.plotly_chart(fig, use_container_width=True)
    
    st.divider()
    
    # Status breakdown
    st.subheader("Document Status")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**By Status:**")
        for status, count in doc_stats['by_status'].items():
            st.write(f"- {status}: {count}")
    
    with col2:
        st.write("**By Type:**")
        for file_type, count in list(doc_stats['by_type'].items())[:5]:
            st.write(f"- {file_type}: {count}")


def show_cost_analysis(metrics, visualizer, days):
    """Show cost analysis"""
    st.header("💰 Cost Analysis")
    
    cost_stats = metrics.cost_metrics.get_cost_analysis(days)
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Cost", f"${cost_stats['total_cost_usd']:.2f}")
    
    with col2:
        st.metric("Query Cost", f"${cost_stats['query_cost_usd']:.2f}")
    
    with col3:
        st.metric("Embedding Cost", f"${cost_stats['embedding_cost_usd']:.2f}")
    
    with col4:
        st.metric("Avg/Query", f"${cost_stats['average_cost_per_query']:.4f}")
    
    st.divider()
    
    # Cost trend chart
    st.subheader("Daily Cost Trend")
    fig = visualizer.create_cost_analysis_chart(days)
    st.plotly_chart(fig, use_container_width=True)
    
    st.divider()
    
    # Cost projection
    st.subheader("Monthly Projection")
    
    daily_avg = cost_stats['total_cost_usd'] / days
    monthly_projection = daily_avg * 30
    
    st.metric("Projected Monthly Cost", f"${monthly_projection:.2f}")
    
    st.info(f"""
    **Cost Breakdown:**
    - Query Processing: ${cost_stats['query_cost_usd']:.2f} ({cost_stats['query_cost_usd']/cost_stats['total_cost_usd']*100:.1f}%)
    - Document Embedding: ${cost_stats['embedding_cost_usd']:.2f} ({cost_stats['embedding_cost_usd']/cost_stats['total_cost_usd']*100:.1f}%)
    """)


def show_feedback_analysis(metrics, visualizer, days):
    """Show feedback analysis"""
    st.header("⭐ Feedback Analysis")
    
    stats = metrics.query_metrics.get_query_statistics(days)
    
    # Key metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Positive Feedback", stats['positive_feedback'])
    
    with col2:
        st.metric("Negative Feedback", stats['negative_feedback'])
    
    with col3:
        total_feedback = stats['positive_feedback'] + stats['negative_feedback']
        if total_feedback > 0:
            satisfaction = (stats['positive_feedback'] / total_feedback) * 100
            st.metric("Satisfaction Rate", f"{satisfaction:.1f}%")
        else:
            st.metric("Satisfaction Rate", "N/A")
    
    st.divider()
    
    # Feedback chart
    st.subheader("Feedback Distribution")
    fig = visualizer.create_feedback_analysis_chart(days)
    st.plotly_chart(fig, use_container_width=True)
    
    st.divider()
    
    # Recent feedback
    st.subheader("Recent Feedback")
    
    with metrics.db.get_session() as session:
        from database.models import Feedback, User
        
        feedback_items = session.query(Feedback).join(User).order_by(
            Feedback.created_at.desc()
        ).limit(10).all()
        
        for fb in feedback_items:
            with st.expander(f"{'👍' if fb.rating >= 4 else '👎'} Rating: {fb.rating}/5 - {fb.created_at.strftime('%Y-%m-%d %H:%M')}"):
                st.write(f"**User:** {fb.user.username}")
                if fb.comment:
                    st.write(f"**Comment:** {fb.comment}")


def show_ab_tests(ab_manager):
    """Show A/B tests"""
    st.header("🧪 A/B Tests")
    
    # Create new test
    with st.expander("➕ Create New Test"):
        test_id = st.text_input("Test ID", placeholder="gpt4_vs_claude")
        test_name = st.text_input("Test Name", placeholder="GPT-4 vs Claude")
        test_desc = st.text_area("Description", placeholder="Compare GPT-4 and Claude performance")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Variant A (Control)")
            a_model = st.text_input("Model A", placeholder="gpt-4", key="model_a")
            a_temp = st.slider("Temperature A", 0.0, 1.0, 0.7, key="temp_a")
        
        with col2:
            st.subheader("Variant B (Treatment)")
            b_model = st.text_input("Model B", placeholder="claude-3", key="model_b")
            b_temp = st.slider("Temperature B", 0.0, 1.0, 0.7, key="temp_b")
        
        traffic_split = st.slider("Traffic to Variant B", 0.0, 1.0, 0.5)
        
        if st.button("Create Test"):
            variant_a = {'model': a_model, 'temperature': a_temp}
            variant_b = {'model': b_model, 'temperature': b_temp}
            
            ab_manager.create_test(test_id, test_name, test_desc, variant_a, variant_b, traffic_split)
            st.success(f"Test '{test_name}' created!")
    
    st.divider()
    
    # List active tests
    st.subheader("Active Tests")
    
    tests = ab_manager.list_tests()
    
    if tests:
        for test in tests:
            with st.expander(f"{test['name']} ({test['status']})"):
                test_data = ab_manager.get_test_results(test['test_id'])
                
                if test_data:
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        if st.button("Start", key=f"start_{test['test_id']}"):
                            ab_manager.start_test(test['test_id'])
                            st.rerun()
                    
                    with col2:
                        if st.button("Stop", key=f"stop_{test['test_id']}"):
                            ab_manager.stop_test(test['test_id'])
                            st.rerun()
                    
                    with col3:
                        if st.button("Export Results", key=f"export_{test['test_id']}"):
                            ab_manager.export_test_results(
                                test['test_id'],
                                f"data/ab_test_{test['test_id']}.json"
                            )
                            st.success("Results exported!")
                    
                    # Show results
                    if 'analysis' in test_data:
                        st.write("**Results:**")
                        
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.write("**Variant A:**")
                            st.json(test_data['variant_a'])
                        
                        with col2:
                            st.write("**Variant B:**")
                            st.json(test_data['variant_b'])
                        
                        st.write("**Analysis:**")
                        st.json(test_data['analysis'])
    else:
        st.info("No active tests")


def show_reports(reports, metrics):
    """Show reports"""
    st.header("📋 Reports")
    
    # Report type selector
    report_type = st.selectbox(
        "Report Type",
        ["Daily", "Weekly", "Monthly"]
    )
    
    # Date selector
    if report_type == "Daily":
        report_date = st.date_input("Report Date", datetime.now())
        
        if st.button("Generate Daily Report"):
            report = reports.generate_daily_report(datetime.combine(report_date, datetime.min.time()))
            st.json(report)
            
            # Export options
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("Export CSV"):
                    filepath = f"data/reports/daily_{report_date}.csv"
                    reports.export_to_csv(report, filepath)
                    st.success(f"Exported to {filepath}")
            
            with col2:
                if st.button("Export JSON"):
                    filepath = f"data/reports/daily_{report_date}.json"
                    reports.export_to_json(report, filepath)
                    st.success(f"Exported to {filepath}")
            
            with col3:
                if st.button("Export PDF"):
                    try:
                        filepath = f"data/reports/daily_{report_date}.pdf"
                        reports.export_to_pdf(report, filepath)
                        st.success(f"Exported to {filepath}")
                    except ImportError:
                        st.error("reportlab not installed. Install with: pip install reportlab")
    
    elif report_type == "Monthly":
        col1, col2 = st.columns(2)
        
        with col1:
            year = st.number_input("Year", min_value=2020, max_value=2030, value=datetime.now().year)
        
        with col2:
            month = st.number_input("Month", min_value=1, max_value=12, value=datetime.now().month)
        
        if st.button("Generate Monthly Report"):
            report = reports.generate_monthly_report(year, month)
            st.json(report)
            
            # Export options
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("Export CSV"):
                    filepath = f"data/reports/monthly_{year}_{month:02d}.csv"
                    reports.export_to_csv(report, filepath)
                    st.success(f"Exported to {filepath}")
            
            with col2:
                if st.button("Export JSON"):
                    filepath = f"data/reports/monthly_{year}_{month:02d}.json"
                    reports.export_to_json(report, filepath)
                    st.success(f"Exported to {filepath}")
            
            with col3:
                if st.button("Export PDF"):
                    try:
                        filepath = f"data/reports/monthly_{year}_{month:02d}.pdf"
                        reports.export_to_pdf(report, filepath)
                        st.success(f"Exported to {filepath}")
                    except ImportError:
                        st.error("reportlab not installed. Install with: pip install reportlab")


if __name__ == "__main__":
    main()
