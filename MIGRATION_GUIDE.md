# RAGenius Migration Guide

## 🎯 Purpose

This guide helps you migrate from legacy SQLite-based monitoring to modern Prometheus/PostgreSQL-based monitoring and analytics.

## 📋 Table of Contents

1. [Quick Migration Checklist](#quick-migration-checklist)
2. [Metrics Collection Migration](#metrics-collection-migration)
3. [Dashboard Migration](#dashboard-migration)
4. [Import Updates](#import-updates)
5. [Configuration Changes](#configuration-changes)
6. [Testing Your Migration](#testing-your-migration)
7. [Rollback Plan](#rollback-plan)

## ✅ Quick Migration Checklist

### Phase 1: Preparation (Day 1)

- [ ] Read this migration guide completely
- [ ] Backup your current database
- [ ] Install required dependencies (already done if you ran `pip install -r requirements.txt`)
- [ ] Set up PostgreSQL database
- [ ] Set up Redis for caching (optional but recommended)
- [ ] Set up Sentry account (optional but recommended)

### Phase 2: Code Updates (Day 2-3)

- [ ] Update metrics collection code
- [ ] Update dashboard imports
- [ ] Update configuration files
- [ ] Run tests to verify changes
- [ ] Review deprecation warnings

### Phase 3: Deployment (Day 4-5)

- [ ] Deploy to staging environment
- [ ] Run parallel monitoring (old + new) for 24 hours
- [ ] Validate metrics accuracy
- [ ] Deploy to production
- [ ] Monitor for issues

### Phase 4: Cleanup (Week 2+)

- [ ] Verify new system is stable
- [ ] Remove legacy code imports
- [ ] Archive old SQLite databases
- [ ] Update documentation

## 🔄 Metrics Collection Migration

### Before (Legacy SQLite)

```python
# OLD CODE (monitoring/metrics_collector.py)
from monitoring import get_collector

collector = get_collector()
collector.record_query(
    query_text="What is RAG?",
    response_time=0.5,
    success=True
)

# Get metrics
metrics = collector.get_metrics()
print(f"Total queries: {metrics['total_queries']}")
```

### After: Option 1 - Production Monitoring (Prometheus)

```python
# NEW CODE (monitoring/metrics.py)
from monitoring import metrics_collector, track_query_time

# Simple counter
metrics_collector.increment_counter("queries_total")

# Using decorator
@track_query_time
def process_query(query_text):
    # Your query logic
    return response

# Manual timing
with metrics_collector.track_time("custom_operation"):
    # Your operation
    pass

# Get Prometheus metrics (for /metrics endpoint)
prometheus_output = metrics_collector.get_metrics()
```

### After: Option 2 - Analytics (PostgreSQL)

```python
# NEW CODE (analytics/metrics.py)
from analytics.metrics import MetricsCollector
from database import DatabaseManager

# Initialize
db = DatabaseManager()
metrics = MetricsCollector(db)

# Collect metrics
stats = metrics.collect_all_metrics(days=30)

# Access specific metrics
print(f"Total users: {stats['user_metrics']['total_users']}")
print(f"Average response time: {stats['query_metrics']['avg_response_time']}")
```

### Migration Script

```python
"""
migrate_metrics.py - Migrate SQLite metrics to PostgreSQL
"""
import sqlite3
from datetime import datetime
from database import DatabaseManager
from database.models import User, QueryHistory

def migrate_metrics():
    # Connect to old SQLite database
    old_db = sqlite3.connect('data/metrics.db')
    old_cursor = old_db.cursor()
    
    # Connect to new PostgreSQL database
    new_db = DatabaseManager()
    
    try:
        # Migrate users
        old_cursor.execute("SELECT * FROM users")
        for row in old_cursor.fetchall():
            user = User(
                username=row[1],
                email=row[2],
                created_at=datetime.fromisoformat(row[3])
            )
            new_db.session.add(user)
        
        # Migrate query history
        old_cursor.execute("SELECT * FROM queries")
        for row in old_cursor.fetchall():
            query = QueryHistory(
                user_id=row[1],
                query_text=row[2],
                response_time=row[3],
                success=row[4],
                created_at=datetime.fromisoformat(row[5])
            )
            new_db.session.add(query)
        
        new_db.session.commit()
        print("✅ Migration completed successfully")
        
    except Exception as e:
        new_db.session.rollback()
        print(f"❌ Migration failed: {e}")
        raise
    
    finally:
        old_db.close()
        new_db.close()

if __name__ == "__main__":
    migrate_metrics()
```

## 📊 Dashboard Migration

### Before (Legacy Dashboard)

```bash
# OLD
streamlit run monitoring/dashboard.py
```

### After (Modern Dashboard)

```bash
# NEW
streamlit run analytics/dashboard.py
```

### Feature Comparison

| Feature | Legacy (`monitoring/`) | Modern (`analytics/`) |
|---------|------------------------|------------------------|
| Database | SQLite | PostgreSQL |
| Real-time metrics | ✅ | ✅ |
| Historical analytics | ❌ | ✅ |
| A/B testing | ❌ | ✅ |
| Cost tracking | ❌ | ✅ |
| User segmentation | ❌ | ✅ |
| Custom reports | ❌ | ✅ |
| Export capabilities | ❌ | ✅ (CSV, Excel, PDF) |
| Visualizations | Basic | Advanced (Plotly) |

## 🔧 Import Updates

### Step 1: Find all legacy imports

```bash
# Search for deprecated imports
grep -r "from monitoring import get_collector" .
grep -r "from monitoring.metrics_collector" .
grep -r "from monitoring.performance_tracker" .
```

### Step 2: Update imports

```python
# ❌ BEFORE (Deprecated)
from monitoring import get_collector
from monitoring.metrics_collector import MetricsCollector
from monitoring.performance_tracker import get_tracker

collector = get_collector()
tracker = get_tracker()

# ✅ AFTER (Production Monitoring)
from monitoring import metrics_collector, track_query_time

# Use directly - no initialization needed
metrics_collector.increment_counter("queries_total")

# ✅ AFTER (Analytics)
from analytics.metrics import MetricsCollector
from database import DatabaseManager

db = DatabaseManager()
metrics = MetricsCollector(db)
stats = metrics.collect_all_metrics()
```

### Step 3: Update function calls

```python
# ❌ BEFORE
collector.record_query(query_text, response_time, success)
tracker.track_performance("operation_name", duration)

# ✅ AFTER (Monitoring)
metrics_collector.increment_counter("queries_total")
metrics_collector.observe("query_duration_seconds", response_time)

# ✅ AFTER (Analytics) - automatic tracking via database
# QueryHistory is automatically created when you save queries
from database.query_service import QueryService
query_service = QueryService(db)
query_service.save_query(user_id, query_text, response, response_time)
```

## ⚙️ Configuration Changes

### Environment Variables

Add these to your `.env` file:

```bash
# Database (required for analytics)
DATABASE_URL=postgresql://user:password@localhost:5432/ragenius

# Sentry (optional - error tracking)
SENTRY_DSN=https://your-sentry-dsn@sentry.io/project-id
SENTRY_ENVIRONMENT=production
SENTRY_TRACES_SAMPLE_RATE=0.1

# Redis (optional - caching)
REDIS_URL=redis://localhost:6379/0

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json  # or 'text'
LOG_FILE=logs/app.log

# Metrics
ENABLE_PROMETHEUS=true
METRICS_PORT=9090
```

### Database Setup

```bash
# 1. Install PostgreSQL (if not already installed)
# Windows: Download from https://www.postgresql.org/download/windows/
# Mac: brew install postgresql
# Linux: sudo apt-get install postgresql

# 2. Create database
createdb ragenius

# 3. Run migrations
alembic upgrade head

# 4. Verify connection
python -c "from database import DatabaseManager; db = DatabaseManager(); print('✅ Connected')"
```

### Sentry Setup (Optional)

```python
# In your main application file
from monitoring import init_sentry

init_sentry(
    dsn="your-sentry-dsn",
    environment="production",
    traces_sample_rate=0.1
)
```

## 🧪 Testing Your Migration

### Test 1: Verify Imports

```python
# test_migration.py
import warnings

def test_imports():
    """Test that all new imports work"""
    
    # Test monitoring imports
    from monitoring import (
        init_sentry,
        metrics_collector,
        setup_logging,
        get_logger
    )
    
    # Test analytics imports
    from analytics.metrics import MetricsCollector
    from analytics.visualizations import AnalyticsVisualizer
    
    # Test database imports
    from database import DatabaseManager
    
    print("✅ All imports successful")

def test_deprecation_warnings():
    """Test that deprecated code shows warnings"""
    
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        
        # Import deprecated module
        from monitoring.metrics_collector import get_collector
        
        # Should have deprecation warning
        assert len(w) > 0
        assert issubclass(w[-1].category, DeprecationWarning)
        print("✅ Deprecation warnings working")

if __name__ == "__main__":
    test_imports()
    test_deprecation_warnings()
```

### Test 2: Verify Metrics Collection

```python
# test_metrics.py
from monitoring import metrics_collector
from analytics.metrics import MetricsCollector
from database import DatabaseManager

def test_prometheus_metrics():
    """Test Prometheus metrics collection"""
    
    # Increment counter
    metrics_collector.increment_counter("test_counter")
    
    # Observe histogram
    metrics_collector.observe("test_duration", 0.5)
    
    # Get metrics
    output = metrics_collector.get_metrics()
    assert "test_counter" in output
    print("✅ Prometheus metrics working")

def test_analytics_metrics():
    """Test analytics metrics collection"""
    
    db = DatabaseManager()
    metrics = MetricsCollector(db)
    
    # Collect metrics
    stats = metrics.collect_all_metrics(days=7)
    
    assert "user_metrics" in stats
    assert "query_metrics" in stats
    print("✅ Analytics metrics working")

if __name__ == "__main__":
    test_prometheus_metrics()
    test_analytics_metrics()
```

### Test 3: Run Full Test Suite

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=. --cov-report=html

# View coverage report
open htmlcov/index.html  # Mac
start htmlcov/index.html  # Windows
```

## 🔙 Rollback Plan

If you encounter issues, you can rollback:

### Option 1: Use Legacy Code

```python
# Temporarily use legacy code (will show warnings)
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

from monitoring.metrics_collector import get_collector
collector = get_collector()
```

### Option 2: Revert Imports

```bash
# Find files that need reverting
git diff HEAD~1 --name-only

# Revert specific file
git checkout HEAD~1 path/to/file.py
```

### Option 3: Database Rollback

```bash
# Rollback last migration
alembic downgrade -1

# Rollback to specific version
alembic downgrade <revision_id>

# Rollback all migrations
alembic downgrade base
```

## 📈 Success Metrics

After migration, verify:

- [ ] All tests passing
- [ ] No critical errors in logs
- [ ] Metrics are being collected
- [ ] Dashboards are working
- [ ] Performance is acceptable (< 10% degradation)
- [ ] Memory usage is stable
- [ ] Database queries are optimized

## 🆘 Troubleshooting

### Issue: "No module named 'monitoring.metrics'"

**Solution:**
```bash
# Reinstall package in editable mode
pip install -e .

# Or add to PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:/path/to/ragenius"
```

### Issue: "DeprecationWarning: monitoring.metrics_collector is deprecated"

**Solution:** This is expected! It means you're using legacy code. Update your imports:

```python
# Change this:
from monitoring.metrics_collector import get_collector

# To this:
from monitoring import metrics_collector
```

### Issue: Database connection error

**Solution:**
```bash
# Check PostgreSQL is running
psql -U postgres -c "SELECT version();"

# Check DATABASE_URL in .env
echo $DATABASE_URL

# Test connection
python -c "from database import DatabaseManager; DatabaseManager()"
```

### Issue: Metrics not appearing in Prometheus

**Solution:**
```python
# Verify metrics endpoint
import requests
response = requests.get("http://localhost:8000/metrics")
print(response.text)

# Check Prometheus configuration
cat deployment/prometheus/prometheus-config.yaml
```

## 📚 Additional Resources

- [CODE_ORGANIZATION.md](CODE_ORGANIZATION.md) - Complete codebase organization
- [MONITORING_GUIDE.md](MONITORING_GUIDE.md) - Monitoring setup guide
- [ANALYTICS_GUIDE.md](ANALYTICS_GUIDE.md) - Analytics features guide
- [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) - Production deployment
- [OPERATIONS_MANUAL.md](OPERATIONS_MANUAL.md) - Day-to-day operations

## 🎯 Summary

**Migration Path:**
1. Install PostgreSQL + Redis
2. Run database migrations
3. Update imports in your code
4. Test thoroughly
5. Deploy to production
6. Monitor for 1 week
7. Remove legacy code

**Timeline:**
- **Week 1**: Preparation + Code updates
- **Week 2**: Testing + Staging deployment
- **Week 3**: Production deployment + monitoring
- **Week 4+**: Cleanup + optimization

**Support:**
- Create issue on GitHub
- Check documentation
- Review error logs
- Test in isolation

---

**Last Updated**: 2024-01-01  
**Version**: 2.0.0  
**Need Help?** Open an issue with the `migration` label
