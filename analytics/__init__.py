"""
Analytics Module

Comprehensive analytics and reporting for RAGenius.
"""
from analytics.metrics import (
    MetricsCollector,
    UserMetrics,
    DocumentMetrics,
    QueryMetrics,
    CostMetrics
)

from analytics.visualizations import (
    AnalyticsVisualizer,
    create_engagement_chart,
    create_cost_chart,
    create_performance_chart
)

from analytics.reports import (
    ReportGenerator,
    generate_daily_report,
    generate_monthly_report,
    export_to_csv,
    export_to_pdf
)

from analytics.ab_testing import (
    ABTestManager,
    create_ab_test,
    record_test_result,
    analyze_test_results
)

__all__ = [
    # Metrics
    'MetricsCollector',
    'UserMetrics',
    'DocumentMetrics',
    'QueryMetrics',
    'CostMetrics',
    
    # Visualizations
    'AnalyticsVisualizer',
    'create_engagement_chart',
    'create_cost_chart',
    'create_performance_chart',
    
    # Reports
    'ReportGenerator',
    'generate_daily_report',
    'generate_monthly_report',
    'export_to_csv',
    'export_to_pdf',
    
    # A/B Testing
    'ABTestManager',
    'create_ab_test',
    'record_test_result',
    'analyze_test_results'
]
