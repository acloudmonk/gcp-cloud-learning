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
| 1 | Cloud basics, projects, regions, zones, APIs, Cloud Shell, and billing | Inspect your account and project in Cloud Shell. Explain the difference between a project ID, region, and zone. |
| 2 | IAM principals, roles, permissions, and service accounts | In a guided lab or your learning project, give a lab identity read access to one resource. Verify it can read the resource, verify a write is denied, and remove the lab binding. |
| 3 | VPCs, subnets, firewall rules, and Compute Engine | In a guided lab, create a custom VPC, subnet, and VM. Inspect the VM’s internal IP and applicable firewall rules. Delete the VM, associated disk if retained, and the lab network resources. |
| 4 | Cloud Storage and BigQuery | Upload and retrieve a synthetic file from a private bucket. Use BigQuery Sandbox to query a public dataset and inspect bytes processed. Remove the objects, bucket, and any tables or datasets you created. |
| 5 | Containers, Cloud Run, and Artifact Registry | Deploy a small authenticated HTTP service. Verify it responds with an authorized identity and inspect its request logs. Delete the service and any lab-created images or repositories. |
| 6 | Pub/Sub, Cloud Logging, and Cloud Monitoring | Create a topic and subscription, publish and receive a synthetic message, and inspect a metric or log. Delete the subscription, topic, and any lab-created alerts. |
| 7 | Terraform and repeatable infrastructure | Declare a small resource such as a private bucket. Format and validate the configuration, review the plan, apply it, verify the result, and destroy what you created. Keep state and saved plans local and private. |
| 8 | Deploying and operating a small service | Build the [Cloud Run capstone](../projects/cloud-run-service/README.md). Demonstrate deployment, access control, troubleshooting, and cleanup. |

After each week, record what you built, how you verified it, one thing you learned, and what you cleaned up. Use placeholders in commands, logs, and diagrams you save to Git.

## After the roadmap

For an engineering path, repeat the capstone without a guide and try a guided Google Kubernetes Engine lab. If you want the Associate Cloud Engineer credential, compare your skills with the official exam guide. Google recommends six or more months of hands-on Google Cloud experience. [Associate Cloud Engineer certification](https://cloud.google.com/learn/certification/cloud-engineer)
