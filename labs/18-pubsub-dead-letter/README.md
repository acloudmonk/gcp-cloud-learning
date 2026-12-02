# Module 18 — Route failed Pub/Sub messages to a dead-letter topic

**Time** 30–45 minutes

**Goal** Publish one synthetic message, model a consumer that cannot process it, and inspect the forwarded message on a dead-letter subscription.

A subscriber acknowledges a message after processing it. A negative acknowledgment, or **nack**, asks Pub/Sub to redeliver it. With a dead-letter policy, Pub/Sub can forward a repeatedly unsuccessful message to another topic. The configured delivery attempt limit is approximate. [Dead-letter topics](https://docs.cloud.google.com/pubsub/docs/dead-letter-topics) · [Subscription retry policy](https://docs.cloud.google.com/pubsub/docs/subscription-retry-policy)

## Before you begin

- Review [Lab 06](../06-pubsub-observability/README.md) and [Module 17](../17-eventarc-pubsub/README.md). Use this checkout in Cloud Shell with Bash, `gcloud`, `curl`, and `jq`. Keep the same tab open through cleanup.
- Use a dedicated, billing-enabled learning project where you can enable the Pub/Sub API, create and delete topics and subscriptions, change their IAM policies, publish, and pull messages. Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). [Pub/Sub pricing](https://cloud.google.com/pubsub/pricing)

## 1. Confirm the project and create the messaging resources

Replace `YOUR_LEARNING_PROJECT_ID`. Confirm your active account and project. Run the setup block once and keep these names if you resume.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
LAB_SUFFIX="$(date +%s)-${RANDOM}"
SOURCE_TOPIC="lab18-source-${LAB_SUFFIX}"
SOURCE_SUB="lab18-source-pull-${LAB_SUFFIX}"
DEAD_TOPIC="lab18-dead-${LAB_SUFFIX}"
DEAD_SUB="lab18-dead-pull-${LAB_SUFFIX}"
PROJECT_NUMBER="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"
PUBSUB_AGENT="service-${PROJECT_NUMBER}@gcp-sa-pubsub.iam.gserviceaccount.com"
SOURCE_URL="https://pubsub.googleapis.com/v1/projects/${PROJECT_ID}/subscriptions/${SOURCE_SUB}"

gcloud auth list --filter=status:ACTIVE --format='value(account)'
printf 'Lab project: %s (%s)\n' "$PROJECT_ID" "$PROJECT_NUMBER"
```

Create a subscription on the dead-letter topic before sending any messages. Set the source subscription’s maximum delivery attempts to five. Run the commands in order and resolve errors before continuing.

```bash
gcloud services enable pubsub.googleapis.com --project="$PROJECT_ID"
gcloud pubsub topics create "$SOURCE_TOPIC" "$DEAD_TOPIC" --project="$PROJECT_ID"
gcloud pubsub subscriptions create "$DEAD_SUB" --topic="$DEAD_TOPIC" --project="$PROJECT_ID"
gcloud pubsub subscriptions create "$SOURCE_SUB" --topic="$SOURCE_TOPIC" \
  --dead-letter-topic="projects/${PROJECT_ID}/topics/${DEAD_TOPIC}" \
  --max-delivery-attempts=5 --ack-deadline=30 --project="$PROJECT_ID"
```

## 2. Allow Pub/Sub to forward messages

Give the Google-managed Pub/Sub service agent Publisher on the dead-letter topic and Subscriber on the source subscription. Pub/Sub uses those permissions to forward the message and acknowledge it on the original subscription. It can count delivery attempts once the dead-letter policy and permissions are in place. [Dead-letter IAM requirements](https://docs.cloud.google.com/pubsub/docs/dead-letter-topics)

```bash
gcloud pubsub topics add-iam-policy-binding "$DEAD_TOPIC" \
  --member="serviceAccount:${PUBSUB_AGENT}" --role='roles/pubsub.publisher' --project="$PROJECT_ID"
gcloud pubsub subscriptions add-iam-policy-binding "$SOURCE_SUB" \
  --member="serviceAccount:${PUBSUB_AGENT}" --role='roles/pubsub.subscriber' --project="$PROJECT_ID"

gcloud pubsub subscriptions describe "$SOURCE_SUB" --project="$PROJECT_ID" \
  --format='yaml(deadLetterPolicy,ackDeadlineSeconds)'
```

Confirm the description names the lab dead-letter topic and shows five maximum delivery attempts. If you just enabled Pub/Sub and Google is still creating its service agent, wait briefly and retry the IAM grants.

## 3. Publish and reject one synthetic message

Publish once. Keep the returned ID so you can compare it with the source deliveries. [Publish messages](https://docs.cloud.google.com/pubsub/docs/publisher)

```bash
gcloud pubsub topics publish "$SOURCE_TOPIC" --message='Module 18 synthetic failure' \
  --project="$PROJECT_ID"
```

Define the helpers, then run `reject_one`. Each call pulls one message, prints its ID and reported delivery attempt, and sets its acknowledgment deadline to zero. This simulates a failed consumer without changing the subscription’s configured deadline. The helper passes the short-lived access token to `curl` through standard input. Keep shell tracing off. [Pull API](https://docs.cloud.google.com/pubsub/docs/reference/rest/v1/projects.subscriptions/pull) · [ModifyAckDeadline API](https://docs.cloud.google.com/pubsub/docs/reference/rest/v1/projects.subscriptions/modifyAckDeadline)

```bash
pubsub_api() {
  local access_token
  access_token="$(gcloud auth print-access-token)" || return
  printf 'header = "Authorization: Bearer %s"\n' "$access_token" \
    | curl --config - --silent --show-error --fail-with-body --max-time 30 \
      --header 'Content-Type: application/json' "$@"
}

reject_one() {
  local delivery nack_request
  delivery="$(pubsub_api --data '{"maxMessages":1}' "${SOURCE_URL}:pull")" || return
  nack_request="$(jq -ce '.receivedMessages[0].ackId | strings | select(length > 0)
    | {ackIds: [.], ackDeadlineSeconds: 0}' <<< "$delivery")" || {
    printf '%s\n' 'No source message returned. Check the dead-letter subscription.'
    return 1
  }
  jq -r '.receivedMessages[0] | "Message \(.message.messageId), attempt \(.deliveryAttempt // "unavailable")"' \
    <<< "$delivery"
  pubsub_api --output /dev/null --data "$nack_request" "${SOURCE_URL}:modifyAckDeadline"
}

reject_one
```

Repeat `reject_one` while the source message is still being delivered. Compare the reported IDs and attempts. Check the dead-letter subscription around the configured limit or if a source pull comes back empty or times out. If delivery attempts remain unavailable, check the dead-letter policy and both service-agent IAM grants. Pub/Sub can take more or fewer than five attempts to forward the message.

## 4. Verify forwarding and clean up

Pull from the dead-letter subscription and acknowledge the forwarded message there. Look for the synthetic payload and the `CloudPubSubDeadLetterSourceSubscription` attribute for your source subscription. Pub/Sub wraps the original message as a new message when forwarding it, so use the source attribute and synthetic payload to recognize it. If no item is returned, go back to the source pull and retry. [Inspect forwarded messages](https://docs.cloud.google.com/pubsub/docs/dead-letter-topics)

```bash
gcloud pubsub subscriptions pull "$DEAD_SUB" --limit=1 --auto-ack --project="$PROJECT_ID"
```

Confirm the names identify the lab. Delete both subscriptions before deleting their topics. The grants you added were on lab resources and are removed with those resources. If setup stopped partway through, delete only resources that were created.

```bash
gcloud pubsub subscriptions delete "$SOURCE_SUB" "$DEAD_SUB" --project="$PROJECT_ID"
gcloud pubsub topics delete "$SOURCE_TOPIC" "$DEAD_TOPIC" --project="$PROJECT_ID"
```

Verify that both topics and subscriptions are gone and review the project’s billing. In your notes, record the observed attempts, the source attribute, and which IAM grant enabled each part of forwarding. Use placeholders for project and resource names and message IDs.
