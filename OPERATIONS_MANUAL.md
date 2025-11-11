# RAGenius Operations Manual

Complete operations guide for running RAGenius in production.

## Table of Contents

1. [Daily Operations](#daily-operations)
2. [Monitoring and Alerting](#monitoring-and-alerting)
3. [Incident Response](#incident-response)
4. [Maintenance Procedures](#maintenance-procedures)
5. [Performance Optimization](#performance-optimization)
6. [Security Operations](#security-operations)
7. [Disaster Recovery](#disaster-recovery)

## Daily Operations

### Health Monitoring

Check system health daily:

```bash
# Check all pods
kubectl get pods -n ragenius

# Check health endpoint
curl https://api.yourdomain.com/health | jq .

# Expected response:
# {
#   "status": "healthy",
#   "timestamp": "2024-01-01T00:00:00",
#   "checks": {
#     "database": {"status": "pass"},
#     "redis": {"status": "pass"},
#     "openai": {"status": "pass"}
#   }
# }
```

### Check Metrics

```bash
# Get metrics summary
curl https://api.yourdomain.com/metrics/json | jq .

# Key metrics to monitor:
# - ragenius_queries_total
# - ragenius_errors_total
# - ragenius_query_duration_seconds
```

### Review Logs

```bash
# Check for errors
kubectl logs -l app=ragenius-api --since=1h | grep -i error

# Check audit logs
kubectl exec -it deployment/ragenius-api -- python -c "
from database import DatabaseManager
from core.audit import AuditLogger
db = DatabaseManager()
with db.get_session() as session:
    audit = AuditLogger(session)
    logs = audit.get_logs(severity='ERROR', limit=10)
    for log in logs:
        print(log.message)
"
```

## Monitoring and Alerting

### Prometheus Dashboards

Access Prometheus: `http://prometheus.yourdomain.com`

**Key Queries**:

```promql
# Error rate
rate(ragenius_errors_total[5m])

# Query latency (95th percentile)
histogram_quantile(0.95, rate(ragenius_query_duration_seconds_bucket[5m]))

# Request rate
rate(ragenius_queries_total[5m])

# Success rate
rate(ragenius_queries_total{status="success"}[5m]) / rate(ragenius_queries_total[5m])
```

### Grafana Dashboards

**System Overview**:
- Request rate
- Error rate
- Latency (p50, p95, p99)
- CPU and memory usage

**Business Metrics**:
- Active organizations
- Queries per organization
- Document processing rate
- Storage usage

### Alert Categories

**Critical Alerts** (PagerDuty):
- API is down
- Database connection failed
- High error rate (>10 errors/sec)
- Disk space critical (<10%)

**Warning Alerts** (Slack):
- High query latency (>5s p95)
- Redis connection failed
- High CPU usage (>80%)
- Low success rate (<95%)

## Incident Response

### Incident Severity Levels

**SEV1 - Critical**:
- Service completely down
- Data loss or corruption
- Security breach

**SEV2 - High**:
- Partial service degradation
- Major feature unavailable
- Performance severely degraded

**SEV3 - Medium**:
- Minor feature issue
- Performance degradation
- Non-critical bug

### Incident Response Procedure

**1. Acknowledge**:
```bash
# Acknowledge PagerDuty alert
# Post in #incidents Slack channel
```

**2. Assess**:
```bash
# Check system status
kubectl get pods -n ragenius
kubectl get events --sort-by='.lastTimestamp' | tail -20

# Check health
curl https://api.yourdomain.com/health

# Check metrics
curl https://api.yourdomain.com/metrics/json
```

**3. Mitigate**:

**API Pods Crashing**:
```bash
# Check logs
kubectl logs -l app=ragenius-api --tail=100

# Restart deployment
kubectl rollout restart deployment/ragenius-api

# If issues persist, rollback
kubectl rollout undo deployment/ragenius-api
```

**Database Connection Issues**:
```bash
# Check database status
kubectl exec -it postgres-0 -- psql -U ragenius -c "SELECT 1"

# Check connection pool
kubectl exec -it deployment/ragenius-api -- python -c "
from database import DatabaseManager
db = DatabaseManager()
print(f'Pool size: {db.engine.pool.size()}')
print(f'Overflow: {db.engine.pool.overflow()}')
"

# Increase connection pool if needed
kubectl edit configmap ragenius-config
# Update database.pool_size and database.max_overflow
kubectl rollout restart deployment/ragenius-api
```

**High Memory Usage**:
```bash
# Check memory usage
kubectl top pods -l app=ragenius-api

# Scale horizontally
kubectl scale deployment ragenius-api --replicas=6

# Or increase memory limits
kubectl edit deployment ragenius-api
# Update resources.limits.memory
```

**4. Communicate**:
- Update status page
- Notify affected users
- Post updates in #incidents

**5. Resolve**:
- Verify fix
- Monitor for 30 minutes
- Close incident
- Schedule post-mortem

## Maintenance Procedures

### Scheduled Maintenance

**Pre-Maintenance**:
```bash
# Announce maintenance window
# Enable maintenance mode (optional)

# Take backup
kubectl exec -it postgres-0 -- pg_dump -U ragenius ragenius > backup-$(date +%Y%m%d).sql

# Scale to minimum
kubectl patch hpa ragenius-hpa -p '{"spec":{"minReplicas":2}}'
```

**Post-Maintenance**:
```bash
# Restore normal operation
kubectl patch hpa ragenius-hpa -p '{"spec":{"minReplicas":3}}'

# Verify health
curl https://api.yourdomain.com/health

# Monitor for issues
kubectl logs -l app=ragenius-api -f
```

### Database Migrations

```bash
# Create migration
kubectl exec -it deployment/ragenius-api -- alembic revision -m "description"

# Review migration
kubectl exec -it deployment/ragenius-api -- cat alembic/versions/MIGRATION_ID.py

# Backup database
kubectl exec -it postgres-0 -- pg_dump -U ragenius ragenius > pre-migration-backup.sql

# Run migration
kubectl exec -it deployment/ragenius-api -- alembic upgrade head

# Verify
kubectl exec -it deployment/ragenius-api -- alembic current
```

### Certificate Renewal

```bash
# Check certificate expiry
kubectl get certificate -n ragenius

# Force renewal (if needed)
kubectl delete certificate ragenius-tls
kubectl apply -f deployment/kubernetes/ingress.yaml

# Verify
curl -vI https://api.yourdomain.com 2>&1 | grep "expire date"
```

### Quota Resets

Quotas are reset automatically, but you can trigger manually:

```bash
# Reset monthly quotas (queries)
kubectl exec -it deployment/ragenius-api -- python -c "
from database import DatabaseManager
from core.quota_manager import QuotaManager
db = DatabaseManager()
with db.get_session() as session:
    quota_mgr = QuotaManager(session)
    quota_mgr.reset_monthly_quotas()
    print('Monthly quotas reset')
"

# Reset daily quotas (API calls)
kubectl exec -it deployment/ragenius-api -- python -c "
from database import DatabaseManager
from core.quota_manager import QuotaManager
db = DatabaseManager()
with db.get_session() as session:
    quota_mgr = QuotaManager(session)
    quota_mgr.reset_daily_quotas()
    print('Daily quotas reset')
"
```

## Performance Optimization

### Query Performance

**Analyze slow queries**:
```bash
# Enable slow query logging
kubectl exec -it postgres-0 -- psql -U ragenius -c "
ALTER DATABASE ragenius SET log_min_duration_statement = 1000;
"

# View slow queries
kubectl exec -it postgres-0 -- psql -U ragenius -c "
SELECT query, calls, total_time, mean_time 
FROM pg_stat_statements 
ORDER BY mean_time DESC 
LIMIT 10;
"
```

**Add indexes**:
```sql
-- Audit logs by organization and action
CREATE INDEX idx_audit_org_action ON audit_logs(organization_id, action);

-- Usage logs by event type and timestamp
CREATE INDEX idx_usage_event_time ON usage_logs(event_type, created_at);

-- Documents by organization
CREATE INDEX idx_docs_org ON organization_documents(organization_id, created_at);
```

### Cache Optimization

**Monitor cache hit rate**:
```bash
kubectl exec -it redis-0 -- redis-cli INFO stats | grep keyspace_hits
```

**Increase cache TTL for frequently accessed data**:
```python
# In caching/cache_decorators.py
@with_cache(ttl=3600)  # Cache for 1 hour
def get_organization(org_id):
    ...
```

### Resource Optimization

**Right-size pods**:
```bash
# Check actual resource usage
kubectl top pods -l app=ragenius-api

# Adjust requests to 80% of actual usage
# Adjust limits to 150% of actual usage
```

## Security Operations

### Security Monitoring

**Monitor failed login attempts**:
```bash
kubectl exec -it deployment/ragenius-api -- python -c "
from database import DatabaseManager
from core.audit import AuditLogger, AuditAction
db = DatabaseManager()
with db.get_session() as session:
    audit = AuditLogger(session)
    logs = audit.get_logs(action=AuditAction.LOGIN_FAILED, limit=100)
    print(f'Failed logins: {len(logs)}')
    # Check for suspicious patterns
"
```

**Review access denied events**:
```bash
kubectl exec -it deployment/ragenius-api -- python -c "
from database import DatabaseManager
from core.audit import AuditLogger, AuditAction
db = DatabaseManager()
with db.get_session() as session:
    audit = AuditLogger(session)
    logs = audit.get_logs(action=AuditAction.ACCESS_DENIED, limit=50)
    for log in logs:
        print(f'{log.created_at}: User {log.user_id} - {log.message}')
"
```

### Virus Scanning

**Enable ClamAV scanning**:
```bash
# Install ClamAV
kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: clamav
spec:
  replicas: 1
  selector:
    matchLabels:
      app: clamav
  template:
    metadata:
      labels:
        app: clamav
    spec:
      containers:
        - name: clamav
          image: clamav/clamav:latest
          ports:
            - containerPort: 3310
---
apiVersion: v1
kind: Service
metadata:
  name: clamav
spec:
  ports:
    - port: 3310
  selector:
    app: clamav
EOF

# Update security config
kubectl edit configmap ragenius-config
# Set security.virus_scanning_enabled: true
```

### Rotate Secrets

```bash
# Generate new JWT secret
kubectl create secret generic ragenius-secrets \
  --from-literal=jwt-secret="$(openssl rand -base64 32)" \
  --dry-run=client -o yaml | kubectl apply -f -

# Restart pods to use new secret
kubectl rollout restart deployment/ragenius-api
```

## Disaster Recovery

### Backup Procedures

**Daily Automated Backups**:
```bash
# Add to cron (or k8s CronJob)
0 2 * * * kubectl exec -it postgres-0 -- pg_dump -U ragenius ragenius | gzip > /backups/ragenius-$(date +\%Y\%m\%d).sql.gz
```

**Upload Storage Backups**:
```bash
# If using S3
aws s3 sync /path/to/uploads s3://ragenius-backups/uploads/$(date +%Y%m%d)/

# If using GCS
gsutil -m rsync -r /path/to/uploads gs://ragenius-backups/uploads/$(date +%Y%m%d)/
```

### Recovery Procedures

**Restore Database**:
```bash
# Stop application
kubectl scale deployment ragenius-api --replicas=0

# Restore from backup
gunzip -c backup.sql.gz | kubectl exec -i postgres-0 -- psql -U ragenius ragenius

# Start application
kubectl scale deployment ragenius-api --replicas=3

# Verify
curl https://api.yourdomain.com/health
```

**Restore Files**:
```bash
# If using S3
aws s3 sync s3://ragenius-backups/uploads/20240101/ /path/to/uploads/

# If using GCS
gsutil -m rsync -r gs://ragenius-backups/uploads/20240101/ /path/to/uploads/
```

## Runbooks

### Common Tasks

**Add new organization**:
```bash
kubectl exec -it deployment/ragenius-api -- python -c "
from database import DatabaseManager
from core.multi_tenancy import Organization, apply_tier_limits
db = DatabaseManager()
with db.get_session() as session:
    org = Organization(
        name='New Org',
        slug='new-org',
        tier='professional'
    )
    apply_tier_limits(org)
    session.add(org)
    session.commit()
    print(f'Created organization: {org.id}')
"
```

**Check quota usage**:
```bash
kubectl exec -it deployment/ragenius-api -- python -c "
from database import DatabaseManager
from core.multi_tenancy import Organization
db = DatabaseManager()
with db.get_session() as session:
    org = session.query(Organization).filter_by(slug='org-slug').first()
    print(f'Queries: {org.queries_this_month}/{org.max_queries_per_month}')
    print(f'Storage: {org.current_storage_mb}/{org.max_storage_mb} MB')
"
```

**Manual quota increase**:
```bash
kubectl exec -it deployment/ragenius-api -- python -c "
from database import DatabaseManager
from core.multi_tenancy import Organization
db = DatabaseManager()
with db.get_session() as session:
    org = session.query(Organization).filter_by(slug='org-slug').first()
    org.max_queries_per_month = 100000  # Increase limit
    session.commit()
    print('Quota increased')
"
```

## Contact Information

**On-Call Engineer**: See PagerDuty rotation  
**Escalation**: CTO/VP Engineering  
**Critical Vendors**:
- Cloud Provider Support: [link]
- Database Support: [link]
- OpenAI Support: support@openai.com

## Change Log

| Date | Change | Author |
|------|--------|--------|
| 2024-01-01 | Initial version | DevOps Team |
