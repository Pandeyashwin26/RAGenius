# Performance Monitoring System

## Overview

RAGenius includes a comprehensive performance monitoring system that tracks response times, memory usage, user analytics, API costs, and system health.

## Components

### 1. Performance Tracker (`monitoring/performance_tracker.py`)

Tracks execution metrics for all operations:

- **Response times**: Duration in milliseconds
- **Memory usage**: Before/after/delta in MB
- **CPU usage**: Percentage during operation
- **Error tracking**: Success/failure with error messages
- **User tracking**: Per-user performance metrics

#### Usage

```python
from monitoring import track_performance, get_tracker

# Using decorator (automatic tracking)
@track_performance('query', 'answer_question')
def answer_question(question: str, username: str = None):
    # Your code here
    return answer

# Manual tracking
tracker = get_tracker()
tracker.record_metric(
    operation_type='document',
    operation_name='process_pdf',
    duration_ms=1234.5,
    memory_before_mb=100.0,
    memory_after_mb=120.0,
    cpu_percent=45.2,
    success=True,
    username='john_doe'
)

# Query metrics
avg_duration = tracker.get_average_duration('query', hours=24)
error_rate = tracker.get_error_rate('document', hours=24)
```

### 2. Metrics Collector (`monitoring/metrics_collector.py`)

Collects user analytics and usage patterns:

- **User analytics**: Actions, sessions, IP addresses
- **Query patterns**: Most common queries, response times
- **Document statistics**: Upload stats, processing times
- **API call tracking**: Provider, model, tokens, costs
- **Error logging**: Centralized error tracking

#### Usage

```python
from monitoring import get_collector

collector = get_collector()

# Record user action
collector.record_user_action(
    username='john_doe',
    action='login',
    details={'ip': '192.168.1.1'},
    session_id='abc123'
)

# Record query
collector.record_query(
    question="What is RAG?",
    username='john_doe',
    answer_length=500,
    chunks_retrieved=5,
    response_time_ms=1200,
    tokens_used=350,
    cost_usd=0.0012
)

# Record document upload
collector.record_document_upload(
    filename='manual.pdf',
    username='john_doe',
    file_size_mb=2.5,
    chunks_created=120,
    processing_time_ms=3500,
    total_tokens=15000,
    embedding_cost_usd=0.015
)

# Record API call
collector.record_api_call(
    provider='openrouter',
    model='qwen/qwen-2.5-7b-instruct:free',
    operation='completion',
    tokens_used=350,
    cost_usd=0.0,
    success=True,
    username='john_doe'
)

# Get analytics
common_queries = collector.get_most_common_queries(limit=10, hours=24)
total_cost = collector.get_total_cost(hours=24)
user_stats = collector.get_user_statistics('john_doe', hours=24)
```

### 3. Admin Dashboard (`monitoring/dashboard.py`)

Streamlit-based visualization dashboard showing:

- **Key Metrics**: Total operations, average response time, error rate, total cost
- **Response Time Trends**: Time series charts, distribution by operation type
- **Resource Usage**: Memory and CPU usage over time
- **Query Analytics**: Most common queries, response time distribution
- **Cost Analysis**: Cost trends, distribution by operation, token usage
- **Error Analysis**: Error count, rate, errors by type, recent errors
- **User Analytics**: Top users, user statistics, activity patterns
- **System Health**: Database status, system status, health indicators

#### Launching Dashboard

```powershell
# PowerShell
.\start_dashboard.ps1

# Or manually
streamlit run monitoring/dashboard.py --server.port 8502
```

Access at: http://localhost:8502

## Database Schema

### Performance Metrics

```sql
CREATE TABLE performance_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    operation_type TEXT NOT NULL,      -- 'query', 'document', 'embedding', 'api'
    operation_name TEXT NOT NULL,       -- Specific function name
    duration_ms REAL,                   -- Execution time in milliseconds
    memory_before_mb REAL,              -- Memory before operation
    memory_after_mb REAL,               -- Memory after operation
    memory_delta_mb REAL,               -- Memory change
    cpu_percent REAL,                   -- CPU usage percentage
    success BOOLEAN DEFAULT TRUE,       -- Operation succeeded
    error_message TEXT,                 -- Error details if failed
    username TEXT,                      -- User performing operation
    metadata TEXT                       -- JSON additional data
);
```

### Query Patterns

```sql
CREATE TABLE query_patterns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    username TEXT,
    question TEXT NOT NULL,             -- User's question
    question_length INTEGER,            -- Length of question
    answer_length INTEGER,              -- Length of answer
    chunks_retrieved INTEGER,           -- Number of chunks retrieved
    top_k INTEGER,                      -- Top-K parameter used
    response_time_ms REAL,             -- Response time
    tokens_used INTEGER,                -- Total tokens consumed
    cost_usd REAL,                      -- Cost in USD
    satisfaction_rating INTEGER,        -- User rating (1-5)
    feedback TEXT                       -- User feedback
);
```

### API Calls

```sql
CREATE TABLE api_calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    provider TEXT NOT NULL,             -- 'openai', 'openrouter', 'ollama'
    model TEXT NOT NULL,                -- Model name
    operation TEXT NOT NULL,            -- 'embedding', 'completion'
    tokens_used INTEGER,                -- Tokens consumed
    cost_usd REAL,                      -- Cost in USD
    success BOOLEAN DEFAULT TRUE,
    error_message TEXT,
    username TEXT
);
```

## Integration Guide

### Step 1: Add Decorators to Existing Code

Add `@track_performance` decorators to key functions:

```python
# src/rag_engine.py
from monitoring import track_performance

class RAGEngine:
    @track_performance('query', 'answer_question')
    def answer_question(self, question: str, username: str = None):
        # Existing code...
        return answer

# src/document_processor.py
from monitoring import track_performance

class DocumentProcessor:
    @track_performance('document', 'process')
    def process_document(self, file_path: str, username: str = None):
        # Existing code...
        return chunks

# src/vector_store.py
from monitoring import track_performance

class VectorStore:
    @track_performance('embedding', 'generate')
    def generate_embedding(self, text: str, username: str = None):
        # Existing code...
        return embedding
    
    @track_performance('search', 'vector')
    def search(self, query: str, k: int = 5, username: str = None):
        # Existing code...
        return results
```

### Step 2: Add Cost Tracking

```python
# When making API calls
from monitoring import get_collector

collector = get_collector()

# After LLM call
response = llm.invoke(prompt)
tokens_used = response.usage_metadata.get('total_tokens', 0)

# Calculate cost (example for OpenRouter free models)
cost_usd = 0.0  # Free model

collector.record_api_call(
    provider='openrouter',
    model='qwen/qwen-2.5-7b-instruct:free',
    operation='completion',
    tokens_used=tokens_used,
    cost_usd=cost_usd,
    success=True,
    username=username
)
```

### Step 3: Add Query Tracking

```python
# In answer_question method
from monitoring import get_collector
import time

collector = get_collector()

start_time = time.time()
answer = self.rag_chain.invoke(question)
duration_ms = (time.time() - start_time) * 1000

collector.record_query(
    question=question,
    username=username,
    answer_length=len(answer),
    chunks_retrieved=len(retrieved_docs),
    response_time_ms=duration_ms,
    tokens_used=total_tokens,
    cost_usd=total_cost
)
```

### Step 4: Add Document Upload Tracking

```python
# In document processing
import time
from monitoring import get_collector

collector = get_collector()

start_time = time.time()
chunks = self.process_document(file_path)
processing_time_ms = (time.time() - start_time) * 1000

file_size_mb = Path(file_path).stat().st_size / (1024 * 1024)

collector.record_document_upload(
    filename=Path(file_path).name,
    username=username,
    file_size_mb=file_size_mb,
    chunks_created=len(chunks),
    processing_time_ms=processing_time_ms,
    total_tokens=total_tokens,
    embedding_cost_usd=embedding_cost
)
```

## Performance Alerts

### Setting Up Alerts (Future Enhancement)

Create `monitoring/alerts.py`:

```python
from monitoring import get_tracker, get_collector

class AlertManager:
    def __init__(self):
        self.thresholds = {
            'response_time_ms': 5000,  # Alert if > 5s
            'error_rate': 0.10,         # Alert if > 10%
            'cost_per_hour': 1.0,       # Alert if > $1/hour
            'memory_mb': 1000           # Alert if > 1GB
        }
    
    def check_alerts(self):
        tracker = get_tracker()
        collector = get_collector()
        
        # Check response time
        avg_duration = tracker.get_average_duration('query', hours=1)
        if avg_duration > self.thresholds['response_time_ms']:
            self.send_alert(f"High response time: {avg_duration}ms")
        
        # Check error rate
        error_rate = tracker.get_error_rate('query', hours=1)
        if error_rate > self.thresholds['error_rate']:
            self.send_alert(f"High error rate: {error_rate*100}%")
        
        # Check cost
        cost = collector.get_total_cost(hours=1)
        if cost > self.thresholds['cost_per_hour']:
            self.send_alert(f"High cost: ${cost}")
    
    def send_alert(self, message: str):
        # Send email, Slack, webhook, etc.
        print(f"ALERT: {message}")
```

## Cost Tracking Details

### OpenRouter Pricing (as of 2024)

Free models:
- `qwen/qwen-2.5-7b-instruct:free`: $0 per 1M tokens
- `mistralai/mistral-7b-instruct:free`: $0 per 1M tokens

Paid models:
- `gpt-4`: ~$30 per 1M input tokens, ~$60 per 1M output tokens
- `gpt-3.5-turbo`: ~$0.50 per 1M tokens

### Cost Calculation

```python
def calculate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Calculate API call cost"""
    pricing = {
        'qwen/qwen-2.5-7b-instruct:free': {'input': 0.0, 'output': 0.0},
        'gpt-4': {'input': 0.00003, 'output': 0.00006},
        'gpt-3.5-turbo': {'input': 0.0000005, 'output': 0.0000005}
    }
    
    if model not in pricing:
        return 0.0
    
    input_cost = input_tokens * pricing[model]['input']
    output_cost = output_tokens * pricing[model]['output']
    
    return input_cost + output_cost
```

## Dashboard Features

### Time Range Filters

- Last Hour
- Last 6 Hours
- Last 24 Hours
- Last 7 Days
- Last 30 Days

### Charts

1. **Response Time Trends**: Line chart showing response times over time
2. **Response Time Distribution**: Box plot by operation type
3. **Average Response Time**: Bar chart by operation
4. **Memory Usage Delta**: Line chart of memory changes
5. **CPU Usage**: Line chart of CPU percentage
6. **Most Common Queries**: Table with counts and averages
7. **Query Response Distribution**: Histogram
8. **Cost Trend**: Line chart of costs over time
9. **Cost Distribution**: Pie chart by operation
10. **Token Usage**: Bar chart by model
11. **Errors by Type**: Bar chart
12. **Top Users**: Bar chart of activity
13. **User Statistics**: Table of per-user metrics

### Metrics

- Total Operations
- Average Response Time
- Error Rate
- Total Cost
- Total Queries
- Database Status
- System Status
- Health Status

## Best Practices

### 1. Use Decorators for Automatic Tracking

```python
@track_performance('operation_type', 'operation_name')
def my_function(username: str = None):
    # Code automatically tracked
    pass
```

### 2. Always Pass Username

Pass `username` parameter to enable per-user analytics:

```python
answer = rag_engine.answer_question(question, username='john_doe')
```

### 3. Record API Costs

Always record API calls with cost information:

```python
collector.record_api_call(
    provider='openrouter',
    model=model_name,
    operation='completion',
    tokens_used=tokens,
    cost_usd=cost,
    username=username
)
```

### 4. Monitor Dashboard Regularly

Check dashboard daily for:
- Performance degradation
- Error spikes
- Cost anomalies
- User activity patterns

### 5. Set Up Alerts

Configure alerts for critical thresholds:
- Response time > 5 seconds
- Error rate > 10%
- Hourly cost > budget limit
- Memory usage > 1GB

## File Locations

- **Tracking**: `monitoring/performance_tracker.py`
- **Metrics**: `monitoring/metrics_collector.py`
- **Dashboard**: `monitoring/dashboard.py`
- **Database**: `monitoring/metrics.db` (auto-created)
- **Launcher**: `start_dashboard.ps1`

## Dependencies

```txt
psutil>=7.1.3          # System metrics
plotly>=6.4.0          # Dashboard charts
streamlit>=1.40.1      # Dashboard framework
pandas>=2.2.3          # Data manipulation
```

## Next Steps

1. ✅ Install dependencies: `pip install psutil plotly`
2. ✅ Create monitoring modules
3. ⏳ Integrate decorators into existing code
4. ⏳ Add cost tracking to LLM calls
5. ⏳ Test monitoring with sample operations
6. ⏳ Launch dashboard: `.\start_dashboard.ps1`
7. ⏳ Set up alerting system
8. ⏳ Add monitoring tests

## Support

For issues or questions:
- Check dashboard logs at http://localhost:8502
- Review database: `monitoring/metrics.db`
- Check Streamlit logs in terminal
- Verify decorators are applied correctly

---

**RAGenius Monitoring System** - Track everything, improve continuously! 📊
