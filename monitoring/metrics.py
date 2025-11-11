"""
Metrics Collection and Monitoring

Prometheus-compatible metrics for production monitoring.
"""
import time
import logging
from typing import Dict, Optional, Any
from functools import wraps
from collections import defaultdict
from threading import Lock
from datetime import datetime

logger = logging.getLogger(__name__)


class MetricsCollector:
    """
    Collect and export metrics in Prometheus format
    
    Metrics types:
    - Counter: Monotonically increasing value
    - Gauge: Value that can go up or down
    - Histogram: Distribution of values
    """
    
    def __init__(self):
        self.counters = defaultdict(int)
        self.gauges = {}
        self.histograms = defaultdict(list)
        self.lock = Lock()
        
        # Metric metadata
        self.metric_help = {}
        self.metric_type = {}
    
    def register_counter(self, name: str, help_text: str):
        """Register a counter metric"""
        with self.lock:
            self.metric_help[name] = help_text
            self.metric_type[name] = "counter"
    
    def register_gauge(self, name: str, help_text: str):
        """Register a gauge metric"""
        with self.lock:
            self.metric_help[name] = help_text
            self.metric_type[name] = "gauge"
    
    def register_histogram(self, name: str, help_text: str):
        """Register a histogram metric"""
        with self.lock:
            self.metric_help[name] = help_text
            self.metric_type[name] = "histogram"
    
    def increment_counter(self, name: str, value: float = 1.0, labels: Optional[Dict[str, str]] = None):
        """Increment a counter"""
        metric_key = self._get_metric_key(name, labels)
        with self.lock:
            self.counters[metric_key] += value
    
    def set_gauge(self, name: str, value: float, labels: Optional[Dict[str, str]] = None):
        """Set a gauge value"""
        metric_key = self._get_metric_key(name, labels)
        with self.lock:
            self.gauges[metric_key] = value
    
    def observe_histogram(self, name: str, value: float, labels: Optional[Dict[str, str]] = None):
        """Observe a histogram value"""
        metric_key = self._get_metric_key(name, labels)
        with self.lock:
            self.histograms[metric_key].append(value)
            
            # Keep only last 1000 values to prevent memory issues
            if len(self.histograms[metric_key]) > 1000:
                self.histograms[metric_key] = self.histograms[metric_key][-1000:]
    
    def _get_metric_key(self, name: str, labels: Optional[Dict[str, str]] = None) -> str:
        """Generate metric key with labels"""
        if not labels:
            return name
        
        label_str = ",".join([f'{k}="{v}"' for k, v in sorted(labels.items())])
        return f"{name}{{{label_str}}}"
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get all metrics as dictionary"""
        with self.lock:
            return {
                'counters': dict(self.counters),
                'gauges': dict(self.gauges),
                'histograms': {
                    k: {
                        'count': len(v),
                        'sum': sum(v),
                        'min': min(v) if v else 0,
                        'max': max(v) if v else 0,
                        'avg': sum(v) / len(v) if v else 0
                    }
                    for k, v in self.histograms.items()
                }
            }
    
    def export_prometheus(self) -> str:
        """Export metrics in Prometheus format"""
        lines = []
        
        with self.lock:
            # Export counters
            for name in set(k.split('{')[0] for k in self.counters.keys()):
                if name in self.metric_help:
                    lines.append(f"# HELP {name} {self.metric_help[name]}")
                    lines.append(f"# TYPE {name} counter")
                
                for key, value in self.counters.items():
                    if key.startswith(name):
                        lines.append(f"{key} {value}")
            
            # Export gauges
            for name in set(k.split('{')[0] for k in self.gauges.keys()):
                if name in self.metric_help:
                    lines.append(f"# HELP {name} {self.metric_help[name]}")
                    lines.append(f"# TYPE {name} gauge")
                
                for key, value in self.gauges.items():
                    if key.startswith(name):
                        lines.append(f"{key} {value}")
            
            # Export histograms
            for name in set(k.split('{')[0] for k in self.histograms.keys()):
                if name in self.metric_help:
                    lines.append(f"# HELP {name} {self.metric_help[name]}")
                    lines.append(f"# TYPE {name} histogram")
                
                for key, values in self.histograms.items():
                    if key.startswith(name):
                        # Export histogram buckets
                        sorted_values = sorted(values)
                        buckets = [0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0]
                        
                        for bucket in buckets:
                            count = sum(1 for v in sorted_values if v <= bucket)
                            lines.append(f"{key}_bucket{{le=\"{bucket}\"}} {count}")
                        
                        # +Inf bucket
                        lines.append(f"{key}_bucket{{le=\"+Inf\"}} {len(values)}")
                        lines.append(f"{key}_sum {sum(values)}")
                        lines.append(f"{key}_count {len(values)}")
        
        return "\n".join(lines)
    
    def reset(self):
        """Reset all metrics"""
        with self.lock:
            self.counters.clear()
            self.gauges.clear()
            self.histograms.clear()


# Global metrics collector
metrics_collector = MetricsCollector()

# Register common metrics
metrics_collector.register_counter("ragenius_queries_total", "Total number of queries")
metrics_collector.register_counter("ragenius_documents_processed_total", "Total documents processed")
metrics_collector.register_counter("ragenius_errors_total", "Total errors")
metrics_collector.register_counter("ragenius_api_requests_total", "Total API requests")

metrics_collector.register_gauge("ragenius_active_users", "Number of active users")
metrics_collector.register_gauge("ragenius_documents_count", "Total number of documents")
metrics_collector.register_gauge("ragenius_storage_mb", "Total storage used in MB")

metrics_collector.register_histogram("ragenius_query_duration_seconds", "Query execution time")
metrics_collector.register_histogram("ragenius_document_processing_duration_seconds", "Document processing time")
metrics_collector.register_histogram("ragenius_api_request_duration_seconds", "API request duration")


def track_query_time(func):
    """Decorator to track query execution time"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time
            
            metrics_collector.increment_counter("ragenius_queries_total", labels={"status": "success"})
            metrics_collector.observe_histogram("ragenius_query_duration_seconds", duration)
            
            return result
        except Exception as e:
            duration = time.time() - start_time
            
            metrics_collector.increment_counter("ragenius_queries_total", labels={"status": "error"})
            metrics_collector.increment_counter("ragenius_errors_total", labels={"type": "query"})
            metrics_collector.observe_histogram("ragenius_query_duration_seconds", duration)
            
            raise
    
    return wrapper


def track_document_processing(func):
    """Decorator to track document processing time"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time
            
            metrics_collector.increment_counter("ragenius_documents_processed_total", labels={"status": "success"})
            metrics_collector.observe_histogram("ragenius_document_processing_duration_seconds", duration)
            
            return result
        except Exception as e:
            duration = time.time() - start_time
            
            metrics_collector.increment_counter("ragenius_documents_processed_total", labels={"status": "error"})
            metrics_collector.increment_counter("ragenius_errors_total", labels={"type": "document_processing"})
            metrics_collector.observe_histogram("ragenius_document_processing_duration_seconds", duration)
            
            raise
    
    return wrapper


def track_api_request(func):
    """Decorator to track API request time"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time
            
            metrics_collector.increment_counter("ragenius_api_requests_total", labels={"status": "success"})
            metrics_collector.observe_histogram("ragenius_api_request_duration_seconds", duration)
            
            return result
        except Exception as e:
            duration = time.time() - start_time
            
            metrics_collector.increment_counter("ragenius_api_requests_total", labels={"status": "error"})
            metrics_collector.increment_counter("ragenius_errors_total", labels={"type": "api"})
            metrics_collector.observe_histogram("ragenius_api_request_duration_seconds", duration)
            
            raise
    
    return wrapper


def increment_counter(name: str, value: float = 1.0, **labels):
    """Convenience function to increment a counter"""
    metrics_collector.increment_counter(name, value, labels if labels else None)


def set_gauge(name: str, value: float, **labels):
    """Convenience function to set a gauge"""
    metrics_collector.set_gauge(name, value, labels if labels else None)


def observe(name: str, value: float, **labels):
    """Convenience function to observe a histogram value"""
    metrics_collector.observe_histogram(name, value, labels if labels else None)
