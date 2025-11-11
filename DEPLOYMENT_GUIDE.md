"""
Production Deployment Guide

Complete guide for deploying RAGenius to production with Kubernetes.
"""

# RAGenius Production Deployment Guide

This guide covers deploying RAGenius to a production Kubernetes cluster with full enterprise features.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Infrastructure Setup](#infrastructure-setup)
3. [Configuration](#configuration)
4. [Deployment](#deployment)
5. [Monitoring Setup](#monitoring-setup)
6. [Security Hardening](#security-hardening)
7. [Backup and Recovery](#backup-and-recovery)
8. [Scaling](#scaling)
9. [Troubleshooting](#troubleshooting)

## Prerequisites

### Required Tools

- **Kubernetes cluster** (v1.25+)
  - Managed: GKE, EKS, AKS
  - Self-hosted: kubeadm, k3s, etc.
- **kubectl** (v1.25+)
- **Helm** (v3.0+) - Optional but recommended
- **Domain name** with DNS control
- **SSL certificate** (or cert-manager for Let's Encrypt)

### Required Services

- **PostgreSQL** (v15+) or managed service (RDS, Cloud SQL)
- **Redis** (v7+) or managed service (ElastiCache, MemoryStore)
- **Object Storage** (S3, GCS, Azure Blob) for file uploads
- **Sentry account** for error tracking
- **Stripe account** for billing (if using paid tiers)

### Resource Requirements

**Minimum (Development)**:
- 2 CPU cores
- 4GB RAM
- 50GB storage

**Recommended (Production)**:
- 8 CPU cores
- 16GB RAM
- 200GB storage
- Load balancer with SSL termination

## Infrastructure Setup

### 1. Create Kubernetes Namespace

```bash
kubectl create namespace ragenius
kubectl config set-context --current --namespace=ragenius
```

### 2. Setup PostgreSQL

**Option A: Managed Service (Recommended)**

```bash
# GCP Cloud SQL
gcloud sql instances create ragenius-db \
  --database-version=POSTGRES_15 \
  --tier=db-n1-standard-2 \
  --region=us-central1

# Create database
gcloud sql databases create ragenius --instance=ragenius-db

# Create user
gcloud sql users create ragenius \
  --instance=ragenius-db \
  --password=STRONG_PASSWORD_HERE
```

**Option B: In-Cluster (Development)**

```yaml
# Apply postgres deployment
kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres
spec:
  serviceName: postgres
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
        - name: postgres
          image: postgres:15
          env:
            - name: POSTGRES_DB
              value: ragenius
            - name: POSTGRES_USER
              value: ragenius
            - name: POSTGRES_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: ragenius-secrets
                  key: db-password
          ports:
            - containerPort: 5432
          volumeMounts:
            - name: postgres-data
              mountPath: /var/lib/postgresql/data
  volumeClaimTemplates:
    - metadata:
        name: postgres-data
      spec:
        accessModes: ["ReadWriteOnce"]
        resources:
          requests:
            storage: 50Gi
---
apiVersion: v1
kind: Service
metadata:
  name: postgres
spec:
  ports:
    - port: 5432
  selector:
    app: postgres
EOF
```

### 3. Setup Redis

**Option A: Managed Service**

```bash
# GCP Memorystore
gcloud redis instances create ragenius-cache \
  --size=5 \
  --region=us-central1 \
  --redis-version=redis_7_0
```

**Option B: In-Cluster**

```bash
kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: redis
spec:
  replicas: 1
  selector:
    matchLabels:
      app: redis
  template:
    metadata:
      labels:
        app: redis
    spec:
      containers:
        - name: redis
          image: redis:7-alpine
          ports:
            - containerPort: 6379
          volumeMounts:
            - name: redis-data
              mountPath: /data
      volumes:
        - name: redis-data
          emptyDir: {}
---
apiVersion: v1
kind: Service
metadata:
  name: redis
spec:
  ports:
    - port: 6379
  selector:
    app: redis
EOF
```

## Configuration

### 1. Create Secrets

```bash
# Create secrets file
cat > secrets.yaml <<EOF
apiVersion: v1
kind: Secret
metadata:
  name: ragenius-secrets
type: Opaque
stringData:
  database-url: "postgresql://ragenius:PASSWORD@postgres:5432/ragenius"
  redis-url: "redis://redis:6379/0"
  openai-api-key: "sk-..."
  sentry-dsn: "https://...@sentry.io/..."
  stripe-api-key: "sk_live_..."
  jwt-secret: "$(openssl rand -base64 32)"
  db-password: "$(openssl rand -base64 24)"
EOF

# Apply secrets
kubectl apply -f secrets.yaml

# Delete secrets file
rm secrets.yaml
```

### 2. Apply ConfigMap

```bash
kubectl apply -f deployment/kubernetes/config.yaml
```

### 3. Setup Storage

```bash
kubectl apply -f deployment/kubernetes/config.yaml
# This creates ragenius-uploads-pvc (100Gi)
```

## Deployment

### 1. Deploy Application

```bash
# Apply all Kubernetes manifests
kubectl apply -f deployment/kubernetes/deployment.yaml
kubectl apply -f deployment/kubernetes/hpa.yaml
kubectl apply -f deployment/kubernetes/ingress.yaml

# Wait for rollout
kubectl rollout status deployment/ragenius-api

# Check pods
kubectl get pods -l app=ragenius-api
```

### 2. Setup DNS

```bash
# Get ingress IP
kubectl get ingress ragenius-ingress

# Add DNS records
# api.yourdomain.com -> INGRESS_IP
# app.yourdomain.com -> INGRESS_IP
```

### 3. Setup SSL with cert-manager

```bash
# Install cert-manager
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml

# Create ClusterIssuer
kubectl apply -f - <<EOF
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    email: admin@yourdomain.com
    privateKeySecretRef:
      name: letsencrypt-prod
    solvers:
      - http01:
          ingress:
            class: nginx
EOF
```

### 4. Run Database Migrations

```bash
# Run migrations
kubectl exec -it deployment/ragenius-api -- alembic upgrade head

# Create initial data (optional)
kubectl exec -it deployment/ragenius-api -- python -m database.init_db
```

## Monitoring Setup

### 1. Deploy Prometheus

```bash
kubectl apply -f deployment/prometheus/prometheus-config.yaml
```

### 2. Setup Sentry

Already configured via `SENTRY_DSN` secret. Verify in logs:

```bash
kubectl logs -l app=ragenius-api | grep -i sentry
```

### 3. Setup Grafana (Optional)

```bash
# Install Grafana
helm repo add grafana https://grafana.github.io/helm-charts
helm install grafana grafana/grafana \
  --set adminPassword=admin \
  --set service.type=LoadBalancer

# Add Prometheus datasource
# Import dashboard from deployment/grafana/dashboard.json
```

### 4. Configure Alerts

Edit `deployment/prometheus/prometheus-config.yaml` to add PagerDuty and Slack webhooks:

```yaml
receivers:
  - name: 'pagerduty'
    pagerduty_configs:
      - service_key: 'YOUR_PAGERDUTY_KEY'
  
  - name: 'slack'
    slack_configs:
      - api_url: 'YOUR_SLACK_WEBHOOK_URL'
        channel: '#alerts'
```

Then apply:

```bash
kubectl apply -f deployment/prometheus/prometheus-config.yaml
kubectl rollout restart deployment/prometheus
```

## Security Hardening

### 1. Network Policies

```bash
kubectl apply -f - <<EOF
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: ragenius-network-policy
spec:
  podSelector:
    matchLabels:
      app: ragenius-api
  policyTypes:
    - Ingress
    - Egress
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              name: ingress-nginx
      ports:
        - protocol: TCP
          port: 8000
  egress:
    - to:
        - podSelector:
            matchLabels:
              app: postgres
      ports:
        - protocol: TCP
          port: 5432
    - to:
        - podSelector:
            matchLabels:
              app: redis
      ports:
        - protocol: TCP
          port: 6379
    - to:
        - namespaceSelector: {}
      ports:
        - protocol: TCP
          port: 443  # External APIs (OpenAI, Sentry)
EOF
```

### 2. Pod Security

```bash
kubectl apply -f - <<EOF
apiVersion: policy/v1
kind: PodSecurityPolicy
metadata:
  name: ragenius-psp
spec:
  privileged: false
  allowPrivilegeEscalation: false
  requiredDropCapabilities:
    - ALL
  volumes:
    - 'configMap'
    - 'emptyDir'
    - 'projected'
    - 'secret'
    - 'downwardAPI'
    - 'persistentVolumeClaim'
  runAsUser:
    rule: 'MustRunAsNonRoot'
  seLinux:
    rule: 'RunAsAny'
  fsGroup:
    rule: 'RunAsAny'
EOF
```

### 3. Secrets Management

Consider using external secrets management:

- **Google Secret Manager**
- **AWS Secrets Manager**
- **HashiCorp Vault**

### 4. Enable Audit Logging

Audit logs are automatically created in the database. To export:

```bash
kubectl exec -it deployment/ragenius-api -- python -c "
from database import DatabaseManager
from core.audit import AuditLogger

db = DatabaseManager()
with db.get_session() as session:
    audit = AuditLogger(session)
    logs = audit.get_logs(limit=100)
    for log in logs:
        print(log.to_dict())
"
```

## Backup and Recovery

### 1. Database Backups

```bash
# Automated backups (GCP Cloud SQL)
gcloud sql backups create --instance=ragenius-db

# Manual backup
kubectl exec -it postgres-0 -- pg_dump -U ragenius ragenius > backup.sql

# Restore
kubectl exec -i postgres-0 -- psql -U ragenius ragenius < backup.sql
```

### 2. File Storage Backups

If using PVC:

```bash
# Create snapshot
kubectl apply -f - <<EOF
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshot
metadata:
  name: ragenius-uploads-snapshot
spec:
  volumeSnapshotClassName: standard
  source:
    persistentVolumeClaimName: ragenius-uploads-pvc
EOF
```

If using S3/GCS, backups are automatic.

## Scaling

### 1. Horizontal Scaling

HPA is already configured in `deployment/kubernetes/hpa.yaml`:

- Min: 3 replicas
- Max: 20 replicas
- Targets: 70% CPU, 80% memory, 1000 req/s

Monitor scaling:

```bash
kubectl get hpa ragenius-hpa --watch
```

### 2. Vertical Scaling

Update resource limits in `deployment.yaml`:

```yaml
resources:
  requests:
    memory: "1Gi"
    cpu: "500m"
  limits:
    memory: "4Gi"
    cpu: "2000m"
```

Apply:

```bash
kubectl apply -f deployment/kubernetes/deployment.yaml
```

### 3. Database Scaling

- **Read replicas**: For read-heavy workloads
- **Connection pooling**: Already configured (pool_size=20)
- **Vertical scaling**: Increase instance size

## Troubleshooting

### Check Pod Status

```bash
kubectl get pods
kubectl describe pod POD_NAME
kubectl logs POD_NAME
kubectl logs POD_NAME --previous  # Previous container logs
```

### Check Events

```bash
kubectl get events --sort-by='.lastTimestamp'
```

### Check Health

```bash
# Health check
kubectl exec -it deployment/ragenius-api -- curl localhost:8000/health

# Readiness
kubectl exec -it deployment/ragenius-api -- curl localhost:8000/health/ready

# Metrics
kubectl exec -it deployment/ragenius-api -- curl localhost:8000/metrics
```

### Database Connection Issues

```bash
# Test connection
kubectl exec -it deployment/ragenius-api -- python -c "
from database import DatabaseManager
db = DatabaseManager()
with db.get_session() as session:
    result = session.execute('SELECT version()')
    print(list(result))
"
```

### View Logs

```bash
# Real-time logs
kubectl logs -f deployment/ragenius-api

# Logs from all replicas
kubectl logs -l app=ragenius-api --tail=100

# JSON logs
kubectl logs deployment/ragenius-api | jq .
```

### Performance Issues

```bash
# Check resource usage
kubectl top pods
kubectl top nodes

# Check HPA
kubectl describe hpa ragenius-hpa

# Check metrics
curl http://api.yourdomain.com/metrics/json | jq .
```

### Emergency Procedures

**Rollback deployment**:
```bash
kubectl rollout undo deployment/ragenius-api
kubectl rollout status deployment/ragenius-api
```

**Scale down**:
```bash
kubectl scale deployment ragenius-api --replicas=1
```

**Restart all pods**:
```bash
kubectl rollout restart deployment/ragenius-api
```

## Post-Deployment Checklist

- [ ] All pods are running
- [ ] Health checks passing
- [ ] SSL certificates valid
- [ ] DNS records correct
- [ ] Database migrations complete
- [ ] Monitoring configured
- [ ] Alerts configured
- [ ] Backups scheduled
- [ ] Security policies applied
- [ ] Load testing completed
- [ ] Documentation updated
- [ ] Team trained on operations

## Support

For issues or questions:

- **GitHub Issues**: https://github.com/yourusername/ragenius
- **Documentation**: See docs/ directory
- **Email**: support@yourdomain.com

## Next Steps

- Review [Operations Manual](OPERATIONS_MANUAL.md)
- Setup [Monitoring Dashboards](deployment/grafana/)
- Configure [Alerting Rules](deployment/prometheus/)
- Read [Security Guide](SECURITY_GUIDE.md)
