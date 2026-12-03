# Lab 06 — Publish a message and observe Pub/Sub

**Time** 30–40 minutes

**Goal** Publish a synthetic message to a Pub/Sub topic, pull and acknowledge it through a subscription, then inspect a publish metric and an audit log.

A publisher sends messages to a **topic**. A **subscription** tracks delivery to a particular consumer. With a pull subscription, the consumer requests messages and acknowledges them after processing. [Pub/Sub subscription overview](https://docs.cloud.google.com/pubsub/docs/subscription-overview)

## Before you begin

- Complete [Lab 01](../01-cloud-shell/README.md). Run the commands in the same Bash session in Cloud Shell so you can reuse the resource names during cleanup.
- Use a dedicated, billing-enabled learning project. Your account needs permission to enable the Pub/Sub API, manage topics and subscriptions, publish and consume messages, and view Monitoring metrics and Admin Activity logs. If your access is limited, use a guided lab with its own project and instructions. [Google Cloud infrastructure training](https://cloud.google.com/learn/training/cloud-infrastructure)
- Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). The lab uses one topic, one subscription, and one small synthetic message. [Pub/Sub pricing](https://cloud.google.com/pubsub/pricing)

## 1. Confirm the project and create lab resources

Replace `YOUR_LEARNING_PROJECT_ID` and run this block once. Confirm the account and project belong to your learning environment. Keep the printed topic ID for the Console exercises.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
LAB_SUFFIX="$(date +%s)-${RANDOM}"
TOPIC="lab06-topic-${LAB_SUFFIX}"
SUBSCRIPTION="lab06-pull-${LAB_SUFFIX}"

gcloud auth list --filter=status:ACTIVE --format='value(account)'
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
printf 'Lab topic ID: %s\n' "$TOPIC"
```

Create the topic and then the pull subscription. Create both before publishing so the subscription can receive the message. Work through any errors before continuing. [Pub/Sub CLI quickstart](https://docs.cloud.google.com/pubsub/docs/publish-receive-messages-gcloud)

```bash
gcloud services enable pubsub.googleapis.com --project="$PROJECT_ID"
gcloud pubsub topics create "$TOPIC" --project="$PROJECT_ID"
gcloud pubsub subscriptions create "$SUBSCRIPTION" --topic="$TOPIC" \
  --project="$PROJECT_ID"
```

## 2. Publish, pull, and acknowledge a message

```bash
gcloud pubsub topics publish "$TOPIC" --message='Module 06 synthetic message' \
  --project="$PROJECT_ID"
date -u '+Published around %Y-%m-%d %H:%M:%S UTC'

gcloud pubsub subscriptions pull "$SUBSCRIPTION" --limit=1 --auto-ack \
  --project="$PROJECT_ID"
```

Check that publish returns a message ID. The pull output should include the same ID and the text `Module 06 synthetic message`. `--auto-ack` acknowledges messages received by this CLI command. If the first pull returns no items, retry the pull without publishing again. A single pull can return fewer messages than requested. [Pull command reference](https://docs.cloud.google.com/sdk/gcloud/reference/pubsub/subscriptions/pull)

## 3. Observe publish requests in Cloud Monitoring

1. In the Google Cloud console, select your learning project. Go to **Pub/Sub > Topics** and open the topic ID printed in step 1.
2. Open **Metrics** and find the **Publish requests** chart. Look for activity near the publish time. A short time range makes the activity easier to see. If the chart is empty, wait a few minutes and refresh because Pub/Sub metrics are sampled and can take time to appear.
3. Note what the chart measures. Publish requests indicate publisher activity. The pull output in step 2 provides evidence that the subscription received this message.

The topic’s Metrics tab displays Cloud Monitoring data for that resource. [Monitor a Pub/Sub topic](https://docs.cloud.google.com/pubsub/docs/monitor-topic) · [Pub/Sub metrics reference](https://docs.cloud.google.com/monitoring/api/metrics_gcp_p_z#pubsub)

## 4. Find the topic-creation audit log

While waiting for metrics, open **Logs Explorer** in the same project. Set a time range that includes topic creation. Replace `YOUR_LEARNING_PROJECT_ID` and `YOUR_TOPIC_ID` in the query, paste it into the query editor, and click **Run query**. [Logs Explorer](https://docs.cloud.google.com/logging/docs/view/logs-explorer-interface) · [Pub/Sub audit logging](https://docs.cloud.google.com/pubsub/docs/audit-logging)

```text
log_id("cloudaudit.googleapis.com/activity")
protoPayload.serviceName="pubsub.googleapis.com"
protoPayload.methodName="google.pubsub.v1.Publisher.CreateTopic"
protoPayload.resourceName="projects/YOUR_LEARNING_PROJECT_ID/topics/YOUR_TOPIC_ID"
```

Expand the matching entry and find the timestamp, method name, and resource name. If nothing matches, check the project and time range, then temporarily omit the resource-name line and look for your topic in the returned entries. This Admin Activity entry shows the topic creation. Use the CLI result and metric to examine message activity.

## 5. Clean up

Confirm the names still refer to your lab resources. Delete the subscription first, then the topic. If a setup step failed, delete the resources you successfully created.

```bash
gcloud pubsub subscriptions delete "$SUBSCRIPTION" --project="$PROJECT_ID"
gcloud pubsub topics delete "$TOPIC" --project="$PROJECT_ID"
```

Confirm both are gone from **Pub/Sub**. The chart and audit entry can remain visible as historical data.

In your notes, explain what you learned from the pulled message, the publish-request metric, and the `CreateTopic` audit entry. Use placeholders for project IDs, resource names, and account details.

## Next lab

Continue to [Lab 07 — Manage a private bucket with Terraform](../07-terraform/README.md).
