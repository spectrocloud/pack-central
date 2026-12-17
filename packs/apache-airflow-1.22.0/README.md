# Apache Airflow

## Overview

Apache Airflow is an open-source platform for developing, scheduling, and monitoring workflows. It allows you to define workflows as code, organize tasks into dependencies, execute them on a schedule, and monitor their execution through a web interface.

Airflow workflows are defined using Python and are represented as Directed Acyclic Graphs (DAGs). A DAG defines the tasks that need to be executed and the order in which they should run.

This pack installs Apache Airflow using the official Apache Airflow Helm chart.

## Prerequisites

Before installing this pack, ensure the following requirements are met:

- Kubernetes 1.32 or later.
- A running Kubernetes cluster.
- Sufficient cluster resources to deploy Apache Airflow and its dependencies.
- Network connectivity between the Airflow components.
- Access to the required container images.

## Pack Contents

This pack deploys the following components and resources, depending on the chart configuration:

- Apache Airflow API Server
- Apache Airflow Scheduler
- Apache Airflow DAG Processor
- Apache Airflow Triggerer
- Apache Airflow Workers
- PostgreSQL
- Redis
- StatsD
- Kubernetes Services
- Service Accounts
- RBAC resources
- ConfigMaps
- Secrets

## Configuration

The pack installs Apache Airflow into the `airflow` namespace by default.

The pack uses Apache Airflow version `3.2.2` with Helm chart version `1.22.0`.

The following table describes the primary configuration parameters and their default values.

| Parameter | Description | Default |
|----------|-------------|---------|
| `pack.namespace` | Namespace where Apache Airflow is installed. | `airflow` |
| `charts.airflow.executor` | Executor used by Apache Airflow to execute tasks. | `CeleryExecutor` |
| `charts.airflow.defaultAirflowRepository` | Default Apache Airflow container image repository. | `apache/airflow` |
| `charts.airflow.defaultAirflowTag` | Default Apache Airflow container image tag. | `3.2.2` |
| `charts.airflow.airflowVersion` | Apache Airflow version used by the chart. | `3.2.2` |
| `charts.airflow.postgresql.enabled` | Enables the PostgreSQL dependency. | `true` |
| `charts.airflow.redis.enabled` | Enables the Redis dependency used by CeleryExecutor. | `true` |
| `charts.airflow.flower.enabled` | Enables the Flower web interface for Celery. | `false` |
| `charts.airflow.pgbouncer.enabled` | Enables PgBouncer for PostgreSQL connection pooling. | `false` |

Additional configuration options can be customized through the Apache Airflow Helm chart values.

### Default Credentials

The chart includes default credentials for the initial Airflow user and the bundled PostgreSQL dependency:

| Component | Parameter | Default |
|----------|-------------|---------|
| Airflow initial user | `charts.airflow.createUserJob.defaultUser.username` | `admin` |
| Airflow initial user | `charts.airflow.createUserJob.defaultUser.password` | `admin` |
| PostgreSQL | `charts.airflow.postgresql.auth.postgresPassword` | `postgres` |

**Important:** These are default credentials provided by the upstream Helm chart. They should be changed before using the deployment in a production environment. Do not expose these credentials in publicly accessible environments.

The bundled PostgreSQL dependency uses a legacy Bitnami image. The upstream chart does not recommend the bundled PostgreSQL configuration for production deployments. Review the database deployment strategy and persistence requirements before using this configuration in production.

## Installation

Deploy the Apache Airflow pack from Palette.

Wait until the pack reaches the **Healthy** state before proceeding with validation.

## Validation

Verify that the Apache Airflow components are running successfully.

```bash
kubectl get all -n airflow
```

Verify the status of the Airflow pods.

```bash
kubectl get pods -n airflow
```

Review the logs of an Airflow component if necessary.

```bash
kubectl logs deployment/airflow-api-server -n airflow
```

## Accessing the Airflow UI

If an Ingress is not configured, forward the Airflow API Server service locally.

```bash
kubectl port-forward svc/airflow-api-server 8080:8080 -n airflow
```

Open the Airflow web interface using a web browser:

```text
http://localhost:8080
```

## Workflow Validation

After accessing the Airflow interface, create or deploy a DAG to validate workflow execution.

A DAG can be defined using Python and should contain one or more tasks with defined dependencies.

Verify that:

- The DAG is detected by Airflow.
- The DAG can be triggered successfully.
- The tasks are scheduled and executed.
- The task status changes to **Success**.
- Task logs can be viewed from the Airflow UI.

## References

- [Apache Airflow](https://airflow.apache.org/)
- [Apache Airflow GitHub Repository](https://github.com/apache/airflow)
- [Apache Airflow 3.2.2 Documentation](https://airflow.apache.org/docs/apache-airflow/3.2.2/)
- [Apache Airflow Helm Chart](https://airflow.apache.org/docs/helm-chart/stable/)