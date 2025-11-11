# Analytics System Documentation

## Overview

RAGenius includes a comprehensive analytics system for tracking user engagement, document processing, query performance, and costs.

## Features

### 1. Admin Analytics Dashboard

Access the analytics dashboard at `http://localhost:8502` (run `start_analytics.ps1`).

**Key Features:**
- Real-time metrics visualization
- User engagement tracking
- Query performance analysis
- Cost monitoring
- Feedback analysis
- A/B testing framework
- Automated report generation

### 2. Metrics Collection

The system tracks:

#### User Metrics
- **Daily Active Users (DAU)** - Users active each day
- **Monthly Active Users (MAU)** - Unique users per month
- **User Retention** - Cohort analysis over 12 weeks
- **Session Duration** - Average time users spend
- **Engagement Score** - Composite metric (0-100)

#### Document Metrics
- **Upload Statistics** - Documents by type and status
- **Processing Success Rate** - Successful vs failed processing
- **Storage Usage** - Total file size in MB
- **Popular Document Types** - Most uploaded formats

#### Query Metrics
- **Total Queries** - Query volume over time
- **Success Rate** - Queries with valid responses
- **Response Time** - Average latency in milliseconds
- **Complexity Analysis** - Simple/medium/complex queries
- **Popular Queries** - Most frequently asked questions

#### Cost Metrics
- **Total API Costs** - Spending on embeddings and completions
- **Cost per Query** - Average cost per user query
- **Cost per Document** - Average embedding cost
- **Daily/Monthly Projections** - Spending forecasts

### 3. User Feedback System

#### Simple Feedback (Thumbs Up/Down)
```python
from analytics.feedback_widget import show_feedback_widget

# In your Streamlit app
show_feedback_widget(query_id, db_manager, user_id)
```

#### Detailed Feedback Form
Users can provide:
- Star rating (1-5)
- Helpful/Not helpful flag
- Written comments
- Issue categories

#### Feedback Analysis
- Satisfaction rate tracking
- Common issues identification
- Feedback trends over time

### 4. A/B Testing Framework

Test different models and configurations:

```python
from analytics.ab_testing import ABTestManager

# Create test manager
ab_manager = ABTestManager(db_manager)

# Create test
test = ab_manager.create_test(
    test_id="gpt4_vs_claude",
    name="GPT-4 vs Claude Comparison",
    description="Compare response quality",
    variant_a={'model': 'gpt-4', 'temperature': 0.7},
    variant_b={'model': 'claude-3', 'temperature': 0.7},
    traffic_split=0.5  # 50% traffic to each variant
)

# Start test
ab_manager.start_test("gpt4_vs_claude")

# Get variant for user
variant = ab_manager.get_variant_for_user("gpt4_vs_claude", user_id)

# Record result
ab_manager.record_test_result(
    "gpt4_vs_claude",
    variant,
    {'response_time': 1234, 'user_satisfaction': 4.5}
)

# Get results
results = ab_manager.get_test_results("gpt4_vs_claude")
```

### 5. Report Generation

#### Daily Reports
```python
from analytics.reports import generate_daily_report

report = generate_daily_report(metrics_collector)
# Contains: DAU, queries, documents, feedback, costs
```

#### Monthly Reports
```python
from analytics.reports import generate_monthly_report

report = generate_monthly_report(metrics_collector, year=2024, month=11)
# Contains: MAU, trends, analysis, insights
```

#### Export Formats
- **CSV** - Tabular data export
- **JSON** - Structured data export
- **PDF** - Professional formatted reports

```python
from analytics.reports import export_to_csv, export_to_pdf

export_to_csv(report, "monthly_report.csv")
export_to_pdf(report, "monthly_report.pdf")
```

## API Reference

### MetricsCollector

```python
from analytics.metrics import MetricsCollector

metrics = MetricsCollector(db_manager)

# Collect all metrics
all_metrics = metrics.collect_all_metrics(days=30)

# User metrics
dau = metrics.user_metrics.get_daily_active_users()
mau = metrics.user_metrics.get_monthly_active_users(2024, 11)
session_duration = metrics.user_metrics.get_average_session_duration(days=30)
engagement = metrics.user_metrics.get_user_engagement_score(user_id)

# Document metrics
doc_stats = metrics.document_metrics.get_document_statistics(days=30)
popular_types = metrics.document_metrics.get_most_popular_document_types(limit=10)
success_rate = metrics.document_metrics.get_processing_success_rate(days=30)

# Query metrics
query_stats = metrics.query_metrics.get_query_statistics(days=30)
complexity = metrics.query_metrics.get_query_complexity_analysis(days=30)
popular_queries = metrics.query_metrics.get_popular_queries(limit=10)

# Cost metrics
costs = metrics.cost_metrics.get_cost_analysis(days=30)
daily_costs = metrics.cost_metrics.get_daily_costs(days=30)
```

### AnalyticsVisualizer

```python
from analytics.visualizations import AnalyticsVisualizer

viz = AnalyticsVisualizer(metrics_collector)

# Create charts
engagement_chart = viz.create_user_engagement_chart(days=30)
success_chart = viz.create_query_success_chart(days=30)
cost_chart = viz.create_cost_analysis_chart(days=30)
doc_types_chart = viz.create_document_types_chart()
feedback_chart = viz.create_feedback_analysis_chart(days=30)
complexity_chart = viz.create_complexity_analysis_chart(days=30)
response_time_chart = viz.create_response_time_chart(days=30)
retention_heatmap = viz.create_retention_heatmap(weeks=12)
```

### ReportGenerator

```python
from analytics.reports import ReportGenerator

reports = ReportGenerator(metrics_collector)

# Generate reports
daily_report = reports.generate_daily_report(date)
weekly_report = reports.generate_weekly_report(start_date)
monthly_report = reports.generate_monthly_report(year, month)

# Export reports
reports.export_to_csv(report, "output.csv")
reports.export_to_json(report, "output.json")
reports.export_to_pdf(report, "output.pdf")
```

### ABTestManager

```python
from analytics.ab_testing import ABTestManager

ab_manager = ABTestManager(db_manager)

# Create and manage tests
test = ab_manager.create_test(test_id, name, desc, variant_a, variant_b, split)
ab_manager.start_test(test_id)
ab_manager.stop_test(test_id)

# Get variant assignment
variant = ab_manager.get_variant_for_user(test_id, user_id)

# Record and analyze results
ab_manager.record_test_result(test_id, variant, metrics)
results = ab_manager.get_test_results(test_id)
all_tests = ab_manager.list_tests()

# Export results
ab_manager.export_test_results(test_id, filepath)
```

## Dashboard Pages

### 1. Overview
- Key metrics cards (DAU, queries, documents, costs)
- User engagement trend
- Query success rate pie chart
- Top queries and document types

### 2. User Metrics
- DAU/MAU statistics
- Average session duration
- User engagement trend chart
- Retention cohort heatmap
- Top engaged users with details

### 3. Query Analytics
- Total queries and success rate
- Average response time
- Feedback rate
- Query complexity distribution
- Response time box plot
- Popular queries table

### 4. Document Stats
- Total documents and storage size
- Average chunks per document
- Processing success rate
- Document type distribution chart
- Status and type breakdowns

### 5. Cost Analysis
- Total costs (queries + embeddings)
- Average cost per query/document
- Daily cost trend with query volume
- Monthly cost projection

### 6. Feedback
- Positive/negative feedback counts
- Satisfaction rate
- Feedback distribution chart
- Recent feedback with comments

### 7. A/B Tests
- Create new tests with variant configurations
- List all active/completed tests
- Start/stop test controls
- Results analysis with statistical comparison
- Export test results

### 8. Reports
- Generate daily/weekly/monthly reports
- Export to CSV/JSON/PDF
- Automated insights generation

## Database Schema

### Feedback Table
```sql
CREATE TABLE feedback (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    query_id INTEGER NOT NULL UNIQUE,
    rating INTEGER,  -- 1-5 stars
    helpful BOOLEAN,  -- Thumbs up/down
    comment TEXT,
    metadata JSON,
    created_at TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (query_id) REFERENCES queries(id)
);
```

## Migration

To apply the analytics database migration:

```bash
# Activate environment
.\venv\Scripts\Activate.ps1

# Run migration
alembic upgrade head
```

Or use the database init tool:

```bash
python database/init_db.py --migrate
```

## Installation

Install analytics dependencies:

```bash
pip install -r requirements.txt
```

Required packages:
- `plotly>=6.4.0` - Charts and visualizations
- `reportlab>=4.2.5` - PDF report generation
- `redis>=5.2.1` - Caching (optional)
- `celery[redis]>=5.4.0` - Async processing (optional)

## Usage Examples

### Example 1: Monitor Daily Performance

```python
from database.database import DatabaseManager
from analytics.metrics import MetricsCollector

db = DatabaseManager()
metrics = MetricsCollector(db)

# Get today's metrics
all_metrics = metrics.collect_all_metrics(days=1)

print(f"DAU: {all_metrics['users']['daily_active']}")
print(f"Queries: {all_metrics['queries']['total_queries']}")
print(f"Success Rate: {all_metrics['queries']['success_rate']}%")
print(f"Cost: ${all_metrics['costs']['total_cost_usd']}")
```

### Example 2: Generate Monthly Report

```python
from analytics.reports import ReportGenerator

reports = ReportGenerator(metrics)
report = reports.generate_monthly_report(2024, 11)

# Export to PDF
reports.export_to_pdf(report, "reports/november_2024.pdf")
```

### Example 3: Track User Engagement

```python
# Get engagement score for specific user
engagement = metrics.user_metrics.get_user_engagement_score(user_id=1)

print(f"Engagement Score: {engagement['engagement_score']}/100")
print(f"Queries: {engagement['query_count']}")
print(f"Documents: {engagement['document_count']}")
print(f"Last Active: {engagement['days_since_last_activity']} days ago")
```

### Example 4: Run A/B Test

```python
from analytics.ab_testing import create_ab_test

# Create test
test = create_ab_test(
    db_manager=db,
    test_id="model_comparison",
    name="GPT-4 vs GPT-3.5",
    description="Compare model quality",
    variant_a={'model': 'gpt-3.5-turbo'},
    variant_b={'model': 'gpt-4'},
    traffic_split=0.3  # 30% get GPT-4
)

test.start()

# In your query handler
variant = test.assign_variant(user_id)
model_config = test.get_variant_config(variant)

# Use the assigned model
response = rag_engine.query(question, model=model_config['model'])

# Record result
test.record_result(variant, {
    'response_time': response_time,
    'user_rating': user_rating
})

# After sufficient data
results = test.get_results_summary()
print(f"Winner: {results['analysis']['recommended_winner']}")
```

## Best Practices

1. **Regular Monitoring**
   - Check dashboard daily for anomalies
   - Review weekly trends
   - Generate monthly reports for stakeholders

2. **Cost Management**
   - Monitor daily costs
   - Set alerts for unusual spikes
   - Track cost per query trends

3. **User Feedback**
   - Encourage feedback on every query
   - Review negative feedback promptly
   - Track satisfaction rate improvements

4. **A/B Testing**
   - Test one variable at a time
   - Run tests for sufficient sample size (min 100 users per variant)
   - Use statistical significance before making decisions

5. **Data Retention**
   - Keep detailed metrics for 90 days
   - Archive monthly aggregates
   - Clean up old test data regularly

## Troubleshooting

### Dashboard won't start
```bash
# Check if port 8502 is available
# Try different port:
streamlit run analytics/dashboard.py --server.port 8503
```

### Missing data in charts
```bash
# Ensure database is initialized
python database/init_db.py --stats

# Check database connection
python -c "from database.database import DatabaseManager; db = DatabaseManager(); print('OK')"
```

### PDF export fails
```bash
# Install reportlab
pip install reportlab
```

### Redis connection errors
Redis is optional. The system will work with in-memory caching if Redis is unavailable.

## Performance Considerations

- **Large Datasets**: Use date ranges to limit queries
- **Chart Rendering**: Plotly charts may be slow with >10,000 points
- **Report Generation**: PDF generation can take 10-30 seconds for large reports
- **Database Queries**: All metrics queries are optimized with indexes

## Security

- **Admin Access**: Dashboard should be restricted to admin users only
- **Data Privacy**: User PII is not exposed in reports
- **Export Security**: Ensure report files are stored securely
- **API Access**: Use authentication for programmatic access

## Future Enhancements

Planned features:
- Real-time alerting (email/Slack)
- Custom dashboard widgets
- ML-powered anomaly detection
- Advanced segmentation (cohorts, user groups)
- Predictive analytics
- Integration with external analytics tools

## Support

For issues or questions:
1. Check logs: `data/logs/analytics.log`
2. Review database health: `python database/init_db.py --stats`
3. Verify dependencies: `pip list | grep -E "plotly|reportlab|sqlalchemy"`

## License

Part of RAGenius project. See main LICENSE file.
