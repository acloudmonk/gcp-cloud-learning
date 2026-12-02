# Google Cloud beginner roadmap

Plan on four to six hours per week. Spend roughly one quarter of the time reading, half doing the lab, and the last quarter verifying, cleaning up, and writing a short note in your own words. Use the official training for guided practice alongside the weekly exercises below. [Google Cloud infrastructure training](https://cloud.google.com/learn/training/cloud-infrastructure)

## Before provisioning resources

- Prefer a temporary training project when a guided lab provides one. When using your own account, use a dedicated learning project with synthetic data and confirm the active project before every change.
- For your own billing account, configure a project-scoped alerts-only budget with an amount you’re willing to spend. Alerts-only budgets notify you while charges can continue. Check prices and regional availability before each deployment, and delete the lab’s resources when you finish. [Cloud Billing budgets](https://docs.cloud.google.com/billing/docs/how-to/budgets) · [Google Cloud Free Program](https://docs.cloud.google.com/free/docs/free-cloud-features)
- Use Cloud Shell for the early exercises. Practice `pwd`, `ls`, `cd`, and `git status` as needed. Use project and region flags explicitly when a command supports them.

## Weekly plan

Find the official guides and introductory videos for each week in the [learning resources](resources.md).

| Week | Learn | Practice and verify |
| --- | --- | --- |
| 1 | Cloud basics, projects, regions, zones, APIs, Cloud Shell, and billing | Run [Lab 01](../labs/01-cloud-shell/README.md). Explain the difference between a project ID, region, and zone. |
| 2 | IAM principals, roles, permissions, and service accounts | Run [Lab 02](../labs/02-iam/README.md). Give a lab identity read access to one bucket, verify that a write is denied, and remove the lab resources. |
| 3 | VPCs, subnets, firewall rules, and Compute Engine | Run [Lab 03](../labs/03-vpc-compute/README.md). Create a custom VPC, subnet, and VM. Inspect the VM’s internal IP and effective firewall rules, then delete the lab resources. |
| 4 | Cloud Storage and BigQuery | Run [Lab 04](../labs/04-storage-bigquery/README.md). Upload and retrieve a synthetic file, query a public table in BigQuery Sandbox, inspect bytes processed, and delete the lab bucket and object. |
| 5 | Containers, Cloud Run, and Artifact Registry | Run [Lab 05](../labs/05-cloud-run/README.md). Build an image, deploy an authenticated HTTP service, test access, inspect request logs, and delete the lab resources. |
| 6 | Pub/Sub, Cloud Logging, and Cloud Monitoring | Run [Lab 06](../labs/06-pubsub-observability/README.md). Publish and acknowledge a synthetic message, inspect the publish metric and a topic-creation audit log, then delete the subscription and topic. |
| 7 | Terraform and repeatable infrastructure | Run [Lab 07](../labs/07-terraform/README.md). Format and validate the configuration, review and apply a plan for a private bucket, verify the result, and destroy the bucket. Keep state and saved plans local and private. |
| 8 | Deploying and operating a small service | Complete the [Cloud Run capstone](../projects/cloud-run-service/README.md). Package a service, deploy it with Terraform, verify IAM access, diagnose a failed request, and clean up. |

After each week, record what you built, how you verified it, one thing you learned, and what you cleaned up. Use placeholders in commands, logs, and diagrams you save to Git.

## After the roadmap

- Repeat the capstone without a guide to practice the deployment and cleanup workflow.
- [Module 09 — Deploy a workload on GKE Autopilot](../labs/09-gke-autopilot/README.md) extends the container work from the capstone. Create a cluster, deploy a sample web app, inspect its Pod and Service, and clean up.
- [Module 10 — Verify and deploy Cloud Run with GitHub Actions](../labs/10-cloud-run-cicd/README.md) adds pull request checks and a manual deployment using short-lived Google Cloud credentials.
- [Module 11 — Query PostgreSQL on Cloud SQL](../labs/11-cloud-sql/README.md) covers a managed relational database, a proxy connection, SQL constraints, and cleanup.
- [Module 12 — Rotate a secret in Secret Manager](../labs/12-secret-manager/README.md) covers secret-level IAM, testing a replacement version, switching an alias, and retiring the old version.
- [Module 13 — Schedule a Cloud Run job](../labs/13-scheduled-cloud-run-job/README.md) covers a container that runs to completion, an authenticated Scheduler trigger, and execution logs.
- [Module 14 — Turn batch failure logs into an alert](../labs/14-monitoring-alerts/README.md) covers a log-based counter, a metric threshold, and incident verification.
- [Module 15 — Measure Cloud Run availability with an SLO](../labs/15-cloud-run-slo/README.md) covers a request-based availability target and how failed requests consume the error budget.
- [Module 16 — Roll back a Cloud Run canary](../labs/16-cloud-run-canary/README.md) covers tagged revision testing, a gradual traffic split, and rollback after a controlled server error.
- [Module 17 — Deliver Pub/Sub events to Cloud Run with Eventarc](../labs/17-eventarc-pubsub/README.md) covers authenticated push delivery, CloudEvents, and matching a delivery to its published message.
- [Module 18 — Route failed Pub/Sub messages to a dead-letter topic](../labs/18-pubsub-dead-letter/README.md) covers negative acknowledgments, delivery attempts, scoped service-agent IAM, and inspecting a forwarded message.
- [Module 19 — Process duplicate events safely with Firestore](../labs/19-firestore-idempotency/README.md) covers atomic receipt and counter updates, concurrent replay, and a private Cloud Run deployment.
- [Module 20 — Orchestrate a Cloud Run job with Workflows](../labs/20-workflows-cloud-run-job/README.md) covers waiting for a batch execution, checking its result, and diagnosing a controlled failure.
- [Module 21 — Queue authenticated HTTP tasks for Cloud Run](../labs/21-cloud-tasks/README.md) covers delayed dispatch, OIDC authentication, bounded retries, and delivery logs.
- [Module 22 — Recover an overwritten Cloud Storage object](../labs/22-storage-versioning/README.md) covers live and noncurrent generations, guarded writes, and lifecycle rules for older versions.
- [Module 23 — Compare BigQuery scans with partition pruning](../labs/23-bigquery-partition-pruning/README.md) covers daily partitions, dry-run byte estimates, and required partition filters.
- If you want the Associate Cloud Engineer credential, compare your skills with the official exam guide. Google recommends six or more months of hands-on Google Cloud experience. [Associate Cloud Engineer certification](https://cloud.google.com/learn/certification/cloud-engineer)
