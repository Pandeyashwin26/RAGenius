# RAGenius Code Organization Guide

## Overview

This document explains the organization of RAGenius codebase after consolidation and cleanup.

## 📁 Directory Structure

```
RAGenius/
├── core/                    # Enterprise core features (NEW)
│   ├── exceptions.py        # Custom exception hierarchy
│   ├── error_handlers.py    # Retry, circuit breaker, graceful degradation
│   ├── multi_tenancy.py     # Organizations, users, quotas
│   ├── quota_manager.py     # Quota enforcement & rate limiting
│   ├── security.py          # File validation, virus scanning
│   ├── audit.py             # Audit logging system
│   └── health.py            # Health checks & system metrics
│
├── monitoring/              # Production monitoring (Prometheus, Sentry)
│   ├── metrics.py           # ✅ USE THIS - Prometheus metrics (NEW)
│   ├── sentry_config.py     # ✅ Sentry error tracking
│   ├── logging_config.py    # ✅ Structured JSON logging
│   ├── metrics_collector.py # ⚠️ DEPRECATED - Legacy SQLite metrics
│   ├── performance_tracker.py # ⚠️ DEPRECATED - Legacy performance tracking
│   └── dashboard.py         # ⚠️ DEPRECATED - Legacy dashboard
│
├── analytics/               # Business analytics (PostgreSQL)
│   ├── metrics.py           # ✅ USE THIS - Analytics (users, queries, costs)
│   ├── dashboard.py         # ✅ USE THIS - Modern analytics dashboard
│   ├── visualizations.py    # ✅ Plotly visualizations
│   ├── reports.py           # ✅ Report generation
│   ├── ab_testing.py        # ✅ A/B testing framework
│   └── feedback_widget.py   # ✅ User feedback collection
│
├── database/                # Database layer
│   ├── database.py          # ✅ DatabaseManager (PostgreSQL)
│   ├── models.py            # ✅ SQLAlchemy models
│   ├── document_service.py  # ✅ Document CRUD operations
│   ├── query_service.py     # ✅ Query CRUD operations
│   ├── vector_store_db.py   # ✅ Vector store with DB
│   └── migrations/          # ✅ Alembic migrations
│
├── api/                     # FastAPI REST API
│   ├── main.py              # ✅ FastAPI application
│   ├── routes/              # ✅ API endpoints
│   │   ├── monitoring.py    # /health, /metrics endpoints
│   │   ├── auth.py          # Authentication endpoints
│   │   ├── documents.py     # Document management
│   │   └── query.py         # Query endpoints
│   └── middleware/          # ✅ Middleware
│       ├── enterprise.py    # Enterprise middleware (NEW)
│       ├── auth.py          # Authentication
│       ├── cors.py          # CORS configuration
│       └── rate_limit.py    # Rate limiting
│
├── src/                     # Core RAG functionality
│   ├── document_processor.py # ✅ Document processing
│   ├── rag_engine.py        # ✅ RAG engine
│   ├── vector_store.py      # ✅ FAISS vector store
│   ├── auth.py              # ✅ Security manager
│   └── config.py            # ✅ Configuration
│
├── advanced_rag/            # Advanced RAG features
│   ├── chunking.py          # ✅ Smart chunking strategies
│   ├── hybrid_search.py     # ✅ Hybrid search (dense + sparse)
│   ├── conversation_memory.py # ✅ Conversation tracking
│   └── answer_quality.py    # ✅ Answer quality scoring
│
├── caching/                 # Redis caching
│   ├── redis_client.py      # ✅ Redis client
│   ├── cache_decorators.py  # ✅ Caching decorators
│   └── cache_warming.py     # ✅ Cache warming strategies
│
├── deployment/              # Deployment configurations
│   ├── kubernetes/          # ✅ K8s manifests
│   │   ├── deployment.yaml
│   │   ├── hpa.yaml
│   │   ├── ingress.yaml
│   │   └── config.yaml
│   └── prometheus/          # ✅ Prometheus config
│       └── prometheus-config.yaml
│
├── app.py                   # ✅ Main Streamlit application
└── app_secure.py            # ✅ Streamlit with authentication
```

## 🔄 Consolidated Components

### 1. Metrics Collection

**BEFORE (3 different implementations):**
- `monitoring/metrics_collector.py` - SQLite-based metrics
- `monitoring/metrics.py` - Prometheus metrics  
- `analytics/metrics.py` - Analytics metrics

**AFTER (Clear separation):**
- ✅ **Use `monitoring/metrics.py`** for:
  - Prometheus metrics
  - Real-time monitoring
  - Production metrics (requests, latency, errors)
  - Exported via `/metrics` endpoint
  
- ✅ **Use `analytics/metrics.py`** for:
  - Business analytics
  - User behavior analysis
  - Cost tracking
  - Historical reporting
  
- ⚠️ **`monitoring/metrics_collector.py`** - DEPRECATED
  - Only for legacy SQLite deployments
  - Will show deprecation warning

**Migration:**
```python
# OLD (deprecated)
from monitoring import get_collector
collector = get_collector()

# NEW (for production monitoring)
from monitoring import metrics_collector
metrics_collector.increment_counter("queries_total")

# NEW (for analytics)
from analytics.metrics import MetricsCollector
from database import DatabaseManager
db = DatabaseManager()
metrics = MetricsCollector(db)
stats = metrics.collect_all_metrics()
```

### 2. Dashboards

**BEFORE (2 different dashboards):**
- `monitoring/dashboard.py` - SQLite-based
- `analytics/dashboard.py` - PostgreSQL-based

**AFTER:**
- ✅ **Use `analytics/dashboard.py`** for:
  - Modern PostgreSQL-based analytics
  - A/B testing support
  - Advanced visualizations
  - Report generation
  
- ⚠️ **`monitoring/dashboard.py`** - DEPRECATED
  - Only for legacy SQLite deployments
  - Shows deprecation warning banner

**Running dashboards:**
```bash
# NEW (recommended)
streamlit run analytics/dashboard.py

# OLD (legacy - shows deprecation warning)
streamlit run monitoring/dashboard.py
```

### 3. Performance Tracking

**Recommendation:**
- ✅ **Use Prometheus metrics** (`monitoring/metrics.py`) for production
- ✅ **Use Analytics** (`analytics/metrics.py`) for business insights
- ⚠️ **Avoid `monitoring/performance_tracker.py`** (deprecated)

## 📊 When to Use What

### Production Monitoring (Real-time, Operations)
**Use: `monitoring/`**
- Health checks: `core/health.py`
- Prometheus metrics: `monitoring/metrics.py`
- Error tracking: `monitoring/sentry_config.py`
- Structured logging: `monitoring/logging_config.py`

```python
from monitoring import init_sentry, metrics_collector, setup_logging

# Setup monitoring
init_sentry(dsn="...")
setup_logging(level="INFO", log_format="json")

# Track metrics
metrics_collector.increment_counter("api_requests_total")
```

### Business Analytics (Historical, Insights)
**Use: `analytics/`**
- User analytics: `analytics/metrics.py` → `UserMetrics`
- Query analytics: `analytics/metrics.py` → `QueryMetrics`
- Cost tracking: `analytics/metrics.py` → `CostMetrics`
- Visualizations: `analytics/visualizations.py`
- Reports: `analytics/reports.py`
- A/B testing: `analytics/ab_testing.py`

```python
from analytics.metrics import MetricsCollector
from database import DatabaseManager

db = DatabaseManager()
metrics = MetricsCollector(db)
stats = metrics.collect_all_metrics(days=30)
```

### Enterprise Features (Security, Multi-tenancy)
**Use: `core/`**
- Error handling: `core/error_handlers.py`
- Security: `core/security.py`
- Audit logs: `core/audit.py`
- Quotas: `core/quota_manager.py`

```python
from core.error_handlers import with_retry
from core.security import file_validator
from core.audit import AuditLogger

@with_retry(max_attempts=3)
def process_document(file_path):
    is_valid, mime_type = file_validator.validate_file(file_path)
    # ...
```

## 🗑️ Deprecated Files

The following files are deprecated and will be removed in future versions:

| File | Replacement | Reason |
|------|-------------|--------|
| `monitoring/metrics_collector.py` | `monitoring/metrics.py` or `analytics/metrics.py` | SQLite → Prometheus/PostgreSQL |
| `monitoring/performance_tracker.py` | `monitoring/metrics.py` | SQLite → Prometheus |
| `monitoring/dashboard.py` | `analytics/dashboard.py` | SQLite → PostgreSQL |
| `monitoring/integration_example.py` | Use official docs | Outdated examples |

**Migration timeline:**
- **Current**: Deprecated files show warnings
- **v2.1**: Deprecated files moved to `legacy/` folder
- **v3.0**: Deprecated files removed

## 🚀 Quick Start Guide

### For New Projects

```python
# 1. Setup monitoring
from monitoring import init_sentry, setup_logging
init_sentry(dsn="your-sentry-dsn")
setup_logging(level="INFO", log_format="json")

# 2. Setup analytics
from database import DatabaseManager
from analytics.metrics import MetricsCollector
db = DatabaseManager()
metrics = MetricsCollector(db)

# 3. Use in your app
from monitoring import metrics_collector, track_query_time

@track_query_time
def process_query(query_text):
    # Your code here
    pass
```

### For Existing Projects (Migration)

```python
# OLD
from monitoring import get_collector
collector = get_collector()

# NEW - Option 1: Production monitoring
from monitoring import metrics_collector
metrics_collector.increment_counter("queries_total")

# NEW - Option 2: Analytics
from analytics.metrics import MetricsCollector
from database import DatabaseManager
db = DatabaseManager()
metrics = MetricsCollector(db)
stats = metrics.collect_all_metrics()
```

## 📝 Import Reference

### ✅ Recommended Imports

```python
# Core enterprise features
from core.exceptions import ValidationError, QuotaExceededError
from core.error_handlers import with_retry, CircuitBreaker
from core.security import file_validator, virus_scanner
from core.audit import AuditLogger
from core.quota_manager import QuotaManager

# Monitoring (Production)
from monitoring import (
    init_sentry, capture_exception,
    metrics_collector, track_query_time,
    setup_logging, get_logger
)

# Analytics (Business Intelligence)
from analytics.metrics import (
    MetricsCollector, UserMetrics, QueryMetrics,
    DocumentMetrics, CostMetrics
)
from analytics.visualizations import AnalyticsVisualizer
from analytics.reports import ReportGenerator

# Database
from database import DatabaseManager
from database.document_service import DocumentService
from database.query_service import QueryService

# RAG Core
from src.document_processor import DocumentProcessor
from src.rag_engine import RAGEngine
from src.vector_store import VectorStore

# Advanced RAG
from advanced_rag.chunking import SmartChunker
from advanced_rag.hybrid_search import HybridSearch
from advanced_rag.conversation_memory import ConversationMemory
```

### ⚠️ Deprecated Imports (Avoid)

```python
# DON'T USE THESE
from monitoring.metrics_collector import get_collector  # Use monitoring.metrics_collector
from monitoring.performance_tracker import get_tracker  # Use monitoring.metrics_collector
from monitoring import get_collector  # Use metrics_collector instead
```

## 🔧 Configuration

### Environment Variables

```bash
# Monitoring
SENTRY_DSN=https://...@sentry.io/...
LOG_LEVEL=INFO
LOG_FORMAT=json

# Database (for analytics)
DATABASE_URL=postgresql://user:pass@host:5432/ragenius

# Redis (for caching)
REDIS_URL=redis://localhost:6379/0

# OpenAI
OPENAI_API_KEY=sk-...
```

## 📚 Documentation Files

- `DEPLOYMENT_GUIDE.md` - Production deployment (Kubernetes)
- `OPERATIONS_MANUAL.md` - Daily operations & incident response
- `ENTERPRISE_SUMMARY.md` - Enterprise features overview
- `ANALYTICS_GUIDE.md` - Analytics features guide
- `MONITORING_GUIDE.md` - Monitoring & observability
- `ADVANCED_RAG_GUIDE.md` - Advanced RAG features

## 🎯 Summary

**Key Principles:**
1. **`monitoring/`** = Real-time production monitoring (Prometheus, Sentry)
2. **`analytics/`** = Historical business analytics (PostgreSQL)
3. **`core/`** = Enterprise features (security, multi-tenancy)
4. **Deprecated files** = Show warnings, will be removed

**Golden Rule:**
- Need metrics NOW? → `monitoring/metrics.py`
- Need analytics LATER? → `analytics/metrics.py`
- Need BOTH? → Use both! They're complementary.

---

**Last Updated**: 2024-01-01  
**Version**: 2.0.0  
**Maintainer**: RAGenius Development Team
