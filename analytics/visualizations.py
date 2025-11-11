"""
Visualizations

Create charts and graphs for analytics.
"""
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

logger = logging.getLogger(__name__)


class AnalyticsVisualizer:
    """Create visualizations for analytics data"""
    
    def __init__(self, metrics_collector):
        self.metrics = metrics_collector
    
    def create_user_engagement_chart(self, days: int = 30) -> go.Figure:
        """
        Create user engagement chart
        
        Args:
            days: Number of days to show
        
        Returns:
            Plotly figure
        """
        dates = []
        dau_counts = []
        
        for i in range(days):
            date = datetime.now() - timedelta(days=i)
            dates.append(date.strftime('%Y-%m-%d'))
            dau = self.metrics.user_metrics.get_daily_active_users(date)
            dau_counts.append(dau)
        
        dates.reverse()
        dau_counts.reverse()
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=dates,
            y=dau_counts,
            mode='lines+markers',
            name='Daily Active Users',
            line=dict(color='#1f77b4', width=2),
            marker=dict(size=6)
        ))
        
        fig.update_layout(
            title='Daily Active Users',
            xaxis_title='Date',
            yaxis_title='Active Users',
            hovermode='x unified',
            template='plotly_white'
        )
        
        return fig
    
    def create_query_success_chart(self, days: int = 30) -> go.Figure:
        """
        Create query success rate chart
        
        Args:
            days: Number of days to show
        
        Returns:
            Plotly figure
        """
        stats = self.metrics.query_metrics.get_query_statistics(days)
        
        fig = go.Figure(data=[
            go.Pie(
                labels=['Successful', 'Failed'],
                values=[
                    stats['success_rate'],
                    100 - stats['success_rate']
                ],
                hole=0.4,
                marker=dict(colors=['#2ecc71', '#e74c3c'])
            )
        ])
        
        fig.update_layout(
            title=f'Query Success Rate ({days} days)',
            annotations=[dict(
                text=f"{stats['success_rate']:.1f}%",
                x=0.5, y=0.5,
                font_size=20,
                showarrow=False
            )]
        )
        
        return fig
    
    def create_cost_analysis_chart(self, days: int = 30) -> go.Figure:
        """
        Create cost analysis chart
        
        Args:
            days: Number of days to show
        
        Returns:
            Plotly figure
        """
        daily_costs = self.metrics.cost_metrics.get_daily_costs(days)
        
        dates = [d['date'] for d in daily_costs]
        costs = [d['cost'] for d in daily_costs]
        queries = [d['queries'] for d in daily_costs]
        
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=('Daily API Costs', 'Query Volume'),
            vertical_spacing=0.15
        )
        
        # Cost chart
        fig.add_trace(
            go.Bar(
                x=dates,
                y=costs,
                name='Cost (USD)',
                marker=dict(color='#3498db')
            ),
            row=1, col=1
        )
        
        # Query volume
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=queries,
                name='Queries',
                line=dict(color='#e74c3c', width=2),
                fill='tozeroy'
            ),
            row=2, col=1
        )
        
        fig.update_xaxes(title_text="Date", row=2, col=1)
        fig.update_yaxes(title_text="Cost (USD)", row=1, col=1)
        fig.update_yaxes(title_text="Query Count", row=2, col=1)
        
        fig.update_layout(
            height=600,
            showlegend=True,
            template='plotly_white'
        )
        
        return fig
    
    def create_document_types_chart(self) -> go.Figure:
        """
        Create document types distribution chart
        
        Returns:
            Plotly figure
        """
        doc_types = self.metrics.document_metrics.get_most_popular_document_types(limit=10)
        
        types = [d['file_type'] for d in doc_types]
        counts = [d['count'] for d in doc_types]
        
        fig = go.Figure(data=[
            go.Bar(
                x=types,
                y=counts,
                marker=dict(
                    color=counts,
                    colorscale='Viridis',
                    showscale=True
                )
            )
        ])
        
        fig.update_layout(
            title='Most Popular Document Types',
            xaxis_title='File Type',
            yaxis_title='Count',
            template='plotly_white'
        )
        
        return fig
    
    def create_feedback_analysis_chart(self, days: int = 30) -> go.Figure:
        """
        Create feedback analysis chart
        
        Args:
            days: Number of days to show
        
        Returns:
            Plotly figure
        """
        stats = self.metrics.query_metrics.get_query_statistics(days)
        
        fig = go.Figure(data=[
            go.Bar(
                x=['Positive', 'Negative'],
                y=[stats['positive_feedback'], stats['negative_feedback']],
                marker=dict(color=['#2ecc71', '#e74c3c'])
            )
        ])
        
        fig.update_layout(
            title=f'User Feedback ({days} days)',
            yaxis_title='Count',
            template='plotly_white',
            showlegend=False
        )
        
        return fig
    
    def create_complexity_analysis_chart(self, days: int = 30) -> go.Figure:
        """
        Create query complexity analysis chart
        
        Args:
            days: Number of days to show
        
        Returns:
            Plotly figure
        """
        complexity = self.metrics.query_metrics.get_query_complexity_analysis(days)
        
        dist = complexity.get('complexity_distribution', {})
        
        fig = go.Figure(data=[
            go.Pie(
                labels=list(dist.keys()),
                values=list(dist.values()),
                marker=dict(colors=['#2ecc71', '#f39c12', '#e74c3c'])
            )
        ])
        
        fig.update_layout(
            title='Query Complexity Distribution',
            template='plotly_white'
        )
        
        return fig
    
    def create_response_time_chart(self, days: int = 30) -> go.Figure:
        """
        Create response time analysis chart
        
        Args:
            days: Number of days to show
        
        Returns:
            Plotly figure
        """
        start_date = datetime.now() - timedelta(days=days)
        
        with self.metrics.db.get_session() as session:
            from database.models import Query
            
            queries = session.query(Query).filter(
                Query.created_at >= start_date,
                Query.response_time.isnot(None)
            ).all()
            
            if not queries:
                return go.Figure()
            
            response_times = [q.response_time for q in queries]
            dates = [q.created_at.strftime('%Y-%m-%d') for q in queries]
            
            fig = go.Figure()
            
            fig.add_trace(go.Box(
                y=response_times,
                name='Response Time',
                marker=dict(color='#3498db')
            ))
            
            fig.update_layout(
                title='Query Response Time Distribution',
                yaxis_title='Response Time (ms)',
                template='plotly_white'
            )
            
            return fig
    
    def create_retention_heatmap(self, weeks: int = 12) -> go.Figure:
        """
        Create user retention heatmap
        
        Args:
            weeks: Number of weeks to show
        
        Returns:
            Plotly figure
        """
        # Get retention data for multiple cohorts
        cohorts = []
        retention_data = []
        
        for i in range(weeks):
            cohort_date = datetime.now() - timedelta(weeks=i)
            retention = self.metrics.user_metrics.get_user_retention(cohort_date)
            
            if retention:
                cohorts.append(cohort_date.strftime('%Y-W%U'))
                retention_data.append([
                    retention.get(f'week_{w}', 0) 
                    for w in range(1, weeks + 1)
                ])
        
        if not retention_data:
            return go.Figure()
        
        fig = go.Figure(data=go.Heatmap(
            z=retention_data,
            x=[f'Week {i}' for i in range(1, weeks + 1)],
            y=cohorts,
            colorscale='RdYlGn',
            text=[[f'{val:.1f}%' for val in row] for row in retention_data],
            texttemplate='%{text}',
            textfont={"size": 10}
        ))
        
        fig.update_layout(
            title='User Retention Cohort Analysis',
            xaxis_title='Weeks Since Sign Up',
            yaxis_title='Cohort',
            template='plotly_white'
        )
        
        return fig


def create_engagement_chart(metrics_collector, days: int = 30) -> go.Figure:
    """
    Convenience function to create engagement chart
    
    Args:
        metrics_collector: MetricsCollector instance
        days: Number of days to show
    
    Returns:
        Plotly figure
    """
    viz = AnalyticsVisualizer(metrics_collector)
    return viz.create_user_engagement_chart(days)


def create_cost_chart(metrics_collector, days: int = 30) -> go.Figure:
    """
    Convenience function to create cost chart
    
    Args:
        metrics_collector: MetricsCollector instance
        days: Number of days to show
    
    Returns:
        Plotly figure
    """
    viz = AnalyticsVisualizer(metrics_collector)
    return viz.create_cost_analysis_chart(days)


def create_performance_chart(metrics_collector, days: int = 30) -> go.Figure:
    """
    Convenience function to create performance chart
    
    Args:
        metrics_collector: MetricsCollector instance
        days: Number of days to show
    
    Returns:
        Plotly figure
    """
    viz = AnalyticsVisualizer(metrics_collector)
    return viz.create_response_time_chart(days)
