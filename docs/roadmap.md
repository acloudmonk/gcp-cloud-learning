# Google Cloud beginner roadmap

Plan on four to six hours per week. Spend roughly one quarter of the time reading, half doing the lab, and the last quarter verifying, cleaning up, and writing a short note in your own words. Lab time estimates can vary with setup and resource provisioning. Use the official training for guided practice alongside the weekly exercises below. [Google Cloud infrastructure training](https://cloud.google.com/learn/training/cloud-infrastructure)

## Before provisioning resources

- Prefer a temporary training project when a guided lab provides one. For most repository labs that create resources, use a dedicated billing-enabled learning project, use synthetic data, and confirm the active account and target project before provisioning. Lab 01 is a setup exercise you can do with no project selected.
- Use a separate project without linked billing for the BigQuery part of Lab 04 and for Module 23. In Lab 04, the Cloud Storage exercise still uses the billing-enabled learning project. [BigQuery Sandbox setup](https://docs.cloud.google.com/bigquery/docs/sandbox)
- For your own billing account, configure a project-scoped alerts-only budget with an amount you’re willing to spend. Alerts-only budgets notify you while charges can continue. Check prices and regional availability before each deployment, and delete the lab’s resources when you finish. [Cloud Billing budgets](https://docs.cloud.google.com/billing/docs/how-to/budgets) · [Google Cloud Free Program](https://docs.cloud.google.com/free/docs/free-cloud-features)
- Follow the [Cloud Shell setup](../README.md#set-up-cloud-shell) to get a copy of the repository and check your account. Use project and region flags explicitly when a command supports them.

## Weekly plan

Follow Weeks 1–8 in order. Start each week with the matching official guides and introductory videos, then run the lab and check the result before cleaning up. [Learning resources](resources.md)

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

## Core course complete

You’ve completed the core course when you can check each item.

- [ ] I completed Labs 01–07 in order, verified each result, and confirmed cleanup for the resources I created.
- [ ] I built the capstone container and deployed the Cloud Run service with Terraform.
- [ ] I confirmed that the unauthenticated request was denied and the authenticated `/health` request returned `200`.
- [ ] I reproduced the intentional `404` on `/missing` and located the failed request in Cloud Logging.
- [ ] I confirmed the Terraform state was empty and the capstone service, runtime account, and image repository were gone.

## Optional labs after the capstone

Pick the optional labs that fit your goals and review the preparation listed for each one. Find the official guides and videos by module number in the [learning resources](resources.md).

### Deploy and operate services

| Module | What you’ll practice | Review first |
| --- | --- | --- |
| [09 — GKE Autopilot](../labs/09-gke-autopilot/README.md) | Deploy a container and inspect its Pod and Service. | [Lab 03](../labs/03-vpc-compute/README.md), [Lab 05](../labs/05-cloud-run/README.md) |
| [10 — GitHub Actions deployment](../labs/10-cloud-run-cicd/README.md) | Check a pull request and deploy with short-lived credentials. | [Lab 05](../labs/05-cloud-run/README.md), [capstone](../projects/cloud-run-service/README.md) |
| [12 — Secret Manager rotation](../labs/12-secret-manager/README.md) | Test a replacement secret, switch an alias, and retire the old version. | [Lab 02](../labs/02-iam/README.md) |
| [14 — Monitoring alerts](../labs/14-monitoring-alerts/README.md) | Turn failure logs into a metric and verify an alert incident. | [Lab 06](../labs/06-pubsub-observability/README.md) |
| [15 — Cloud Run availability](../labs/15-cloud-run-slo/README.md) | Measure how failed requests affect an availability objective and its error budget. | [Capstone](../projects/cloud-run-service/README.md), [Module 14](../labs/14-monitoring-alerts/README.md) |
| [16 — Cloud Run canary rollback](../labs/16-cloud-run-canary/README.md) | Test a tagged revision, split traffic, and roll back a failing release. | [Lab 05](../labs/05-cloud-run/README.md) |

### Process events and background work

| Module | What you’ll practice | Review first |
| --- | --- | --- |
| [13 — Scheduled Cloud Run job](../labs/13-scheduled-cloud-run-job/README.md) | Trigger a batch job on a schedule and verify its execution logs. | [Lab 05](../labs/05-cloud-run/README.md), [Lab 06](../labs/06-pubsub-observability/README.md) |
| [17 — Eventarc delivery](../labs/17-eventarc-pubsub/README.md) | Deliver Pub/Sub events to Cloud Run and match each delivery to its message. | [Lab 05](../labs/05-cloud-run/README.md), [Lab 06](../labs/06-pubsub-observability/README.md) |
| [18 — Pub/Sub dead-letter topics](../labs/18-pubsub-dead-letter/README.md) | Reject a message and inspect it after Pub/Sub forwards it. | [Lab 06](../labs/06-pubsub-observability/README.md), [Module 17](../labs/17-eventarc-pubsub/README.md) |
| [19 — Firestore idempotency](../labs/19-firestore-idempotency/README.md) | Use a transaction to keep repeated CloudEvents from incrementing a counter twice. | [Module 17](../labs/17-eventarc-pubsub/README.md) |
| [20 — Workflows orchestration](../labs/20-workflows-cloud-run-job/README.md) | Start a batch job, wait for completion, and diagnose a controlled failure. | [Module 13](../labs/13-scheduled-cloud-run-job/README.md) |
| [21 — Cloud Tasks](../labs/21-cloud-tasks/README.md) | Schedule an authenticated HTTP request and inspect delivery and retries. | [Capstone](../projects/cloud-run-service/README.md) |

### Store, recover, and query data

| Module | What you’ll practice | Review first |
| --- | --- | --- |
| [11 — PostgreSQL on Cloud SQL](../labs/11-cloud-sql/README.md) | Connect through a proxy and query a small relational database. | [Lab 01](../labs/01-cloud-shell/README.md), [Lab 04](../labs/04-storage-bigquery/README.md) |
| [22 — Cloud Storage recovery](../labs/22-storage-versioning/README.md) | Restore an overwritten object and configure cleanup for older versions. | [Lab 04](../labs/04-storage-bigquery/README.md) |
| [23 — BigQuery partition pruning](../labs/23-bigquery-partition-pruning/README.md) | Compare scan estimates and require a partition filter. | [Lab 04](../labs/04-storage-bigquery/README.md) |

To practice independently, repeat the capstone without its step-by-step guide. If you want the Associate Cloud Engineer credential, compare your skills with the official exam guide. Google recommends six or more months of hands-on Google Cloud experience. [Associate Cloud Engineer certification](https://cloud.google.com/learn/certification/cloud-engineer)
