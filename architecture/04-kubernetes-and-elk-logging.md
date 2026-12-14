# 04 — Kubernetes & ELK Observability Stack

[`deploy/k8s/concierge-workloads.yaml`](../deploy/k8s/concierge-workloads.yaml) deploys the container built from [`deploy/Containerfile`](../deploy/Containerfile), while [`deploy/telemetry_elk/`](../deploy/telemetry_elk/elasticsearch-cluster.yaml) establishes centralized log aggregation inside the `observability` Kubernetes namespace:

- **`telemetry-filebeat` (DaemonSet)**: Tails container stdout logs across cluster nodes.
- **`telemetry-logstash` (Deployment)**: Ingests Beats frames on port `5044` and indexes daily shards (`concierge-logs-%{+YYYY.MM.dd}`).
- **`telemetry-elasticsearch` + `telemetry-kibana`**: Stores indexed traces and exposes search dashboards on port `5601`.
