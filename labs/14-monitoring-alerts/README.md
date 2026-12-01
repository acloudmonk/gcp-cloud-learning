# Module 14 — Turn batch failure logs into an alert

**Time** 25–40 minutes, including time for Monitoring to process the metric

**Goal** Count synthetic batch failures in Cloud Logging and open a Cloud Monitoring incident when a 15-minute window contains a failure. Check the incident in the Console. The policy has no notification channels.

A log-based counter turns matching log entries into metric data. An alerting policy evaluates that metric and opens an incident when its condition is met. This lab writes its own test logs, so you can practice after removing the batch job from [Module 13](../13-scheduled-cloud-run-job/README.md). [Log-based counter metrics](https://docs.cloud.google.com/logging/docs/logs-based-metrics/counter-metrics) · [Metric-based alert behavior](https://docs.cloud.google.com/monitoring/alerts/concepts-indepth)

## Before you begin

- Review [Lab 06](../06-pubsub-observability/README.md). Open this checkout in Cloud Shell and keep the same Bash tab for setup and cleanup. Check that `gcloud alpha monitoring policies create --help` works. If the command is missing, use a Google Cloud CLI installation with the alpha commands available. [Alerting policy CLI reference](https://docs.cloud.google.com/sdk/gcloud/reference/alpha/monitoring/policies/create)
- Use a dedicated, billing-enabled learning project where you can enable APIs, write and delete logs, manage log-based metrics and alerting policies, and view incidents. Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). Custom metric and alerting usage can incur charges. [Google Cloud Observability pricing](https://cloud.google.com/products/observability/pricing)

## 1. Confirm the project and create the counter

From the repository root, replace `YOUR_LEARNING_PROJECT_ID` and run this block once. Confirm the displayed project and account. Keep these names if you resume.

```bash
cd labs/14-monitoring-alerts

PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
LAB_SUFFIX="$(date +%s)-${RANDOM}"
LOG_ID="lab14-batch-${LAB_SUFFIX}"
METRIC_ID="lab14-batch-failures-${LAB_SUFFIX}"
POLICY_NAME="Lab 14 batch failure ${LAB_SUFFIX}"
POLICY_FILE=".local/alert-policy-${LAB_SUFFIX}.json"
LOG_FILTER="log_id(\"${LOG_ID}\") AND resource.type=\"global\" AND severity>=ERROR AND jsonPayload.event=\"batch_failed\""

gcloud auth list --filter=status:ACTIVE --format='value(account)'
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
```

Create the counter before sending test logs. The filter limits it to this lab’s log and counts entries with severity `ERROR` or higher and an event of `batch_failed`. The CLI writes to the `global` resource by default. Resolve any command error before proceeding. [Write log entries with gcloud](https://docs.cloud.google.com/sdk/gcloud/reference/logging/write)

```bash
gcloud services enable logging.googleapis.com monitoring.googleapis.com --project="$PROJECT_ID"
gcloud logging metrics create "$METRIC_ID" --description='Count synthetic lab batch failures' \
  --log-filter="$LOG_FILTER" --project="$PROJECT_ID"
```

## 2. Create the alerting policy

Open [alert-policy.json](alert-policy.json) to see the condition. It sums the counter over a 15-minute alignment window to give delayed log entries time to arrive. The threshold is greater than zero and the retest window is zero, so one test failure can open an incident. Tune thresholds and retest windows for real workloads. [Alerting on log-based metrics](https://docs.cloud.google.com/logging/docs/logs-based-metrics/charts-and-alerts) · [Alert condition behavior](https://docs.cloud.google.com/monitoring/alerts/concepts-indepth)

Render the policy into `.local/`, which Git ignores. Save the returned policy name for cleanup. If the CLI says the metric is unknown just after you created it, wait a few minutes and retry policy creation. Confirm the policy appears under **Monitoring > Alerting** before sending test logs. [Manage alerting policies by API](https://docs.cloud.google.com/monitoring/alerts/using-alerting-api)

```bash
mkdir -p .local
sed -e "s/__POLICY_NAME__/${POLICY_NAME}/g" -e "s/__METRIC_ID__/${METRIC_ID}/g" \
  alert-policy.json > "$POLICY_FILE"
POLICY_RESOURCE="$(gcloud alpha monitoring policies create --policy-from-file="$POLICY_FILE" \
  --project="$PROJECT_ID" --format='value(name)')"
printf 'Alert policy resource: %s\n' "$POLICY_RESOURCE"
```

## 3. Send test logs and verify the incident

Write one successful event and one failed event. Read the entries using the counter’s filter. Only the synthetic failure should appear in the filtered result. If it has yet to arrive, wait briefly and rerun the read command.

```bash
gcloud logging write "$LOG_ID" '{"event":"batch_complete","item_types":3,"total_units":10}' \
  --payload-type=json --severity=INFO --project="$PROJECT_ID"
gcloud logging write "$LOG_ID" '{"event":"batch_failed","reason":"synthetic test"}' \
  --payload-type=json --severity=ERROR --project="$PROJECT_ID"
gcloud logging read "$LOG_FILTER" --freshness=1h --limit=5 \
  --format='table(timestamp,severity,jsonPayload.event)' --project="$PROJECT_ID"
```

1. In **Monitoring > Metrics Explorer**, select the lab project and search for the metric ID. Look for a nonzero point around the time you wrote the failure. The entry can appear in Logs Explorer before the counter updates. Allow up to 10 minutes for the metric to appear. [Troubleshoot log-based metrics](https://docs.cloud.google.com/logging/docs/logs-based-metrics/troubleshooting)
2. In **Monitoring > Alerting**, open the lab policy and look for its incident. If the incident has already closed, look in incident history. Match the opening time and failing metric to the test event.
3. If the filtered log appears but no incident appears, verify that the policy is enabled, that its metric ID matches the created counter, and that the test entry was written after the metric and policy were ready. Write a fresh synthetic failure after confirming those settings.

The Console shows the incident. With an empty notification channel list the lab sends no external notifications.

## 4. Clean up

Confirm `POLICY_RESOURCE`, `METRIC_ID`, and `LOG_ID` identify the lab. Delete the alert policy before deleting its metric, then delete the dedicated test log and the rendered policy file. If setup stopped partway through, remove only what you created.

```bash
gcloud alpha monitoring policies delete "$POLICY_RESOURCE" --project="$PROJECT_ID"
gcloud logging metrics delete "$METRIC_ID" --project="$PROJECT_ID"
gcloud logging logs delete "$LOG_ID" --project="$PROJECT_ID"
rm -- "$POLICY_FILE"
```

Verify that the policy and metric are gone and review project billing. In your notes, explain why the success entry did not increment the counter and what evidence tied the incident to the failed event. Use placeholders for project and resource names.
