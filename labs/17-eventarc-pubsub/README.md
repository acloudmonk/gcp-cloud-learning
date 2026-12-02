# Module 17 — Deliver Pub/Sub events to Cloud Run with Eventarc

**Time** 35–50 minutes

**Goal** Publish a message and trace its ID through Eventarc to a private Cloud Run service. Verify that the service acknowledged the event, then delete the lab resources.

In [Lab 06](../06-pubsub-observability/README.md), you requested messages from a pull subscription. Here Eventarc manages delivery and sends an authenticated HTTP `POST` in CloudEvents format. The lab handler reads the generated message ID from `ce-id` and writes a structured log entry. It keeps the message payload out of the log and returns `204` to acknowledge the request. [Route Pub/Sub events to Cloud Run](https://docs.cloud.google.com/eventarc/standard/docs/run/route-trigger-cloud-pubsub) · [CloudEvents format](https://docs.cloud.google.com/eventarc/docs/cloudevents)

## Before you begin

- Review [Lab 05](../05-cloud-run/README.md) for Docker and Cloud Run authentication. Use this checkout in Cloud Shell with Bash, Docker, and `gcloud`. Keep the same tab open through cleanup.
- Use a dedicated, billing-enabled learning project where you can enable APIs, create Eventarc triggers, Pub/Sub topics, a Cloud Run service, an Artifact Registry repository, and their service accounts. Your user also needs permission to set resource IAM policies, publish a message, and read logs. [Eventarc permissions for Cloud Run targets](https://docs.cloud.google.com/eventarc/docs/roles-permissions)
- Review [billing and cleanup](../../docs/roadmap.md#before-provisioning-resources). Event delivery, service usage, and image storage can incur charges. [Eventarc pricing](https://cloud.google.com/eventarc/pricing) · [Cloud Run pricing](https://cloud.google.com/run/pricing) · [Artifact Registry pricing](https://cloud.google.com/artifact-registry/pricing)

## 1. Confirm the project and build the image

From the repository root, replace `YOUR_LEARNING_PROJECT_ID` and run this block once. Confirm the project and account before provisioning. Reuse the generated names if you resume the lab.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
LEARNER_EMAIL="$(gcloud auth list --filter=status:ACTIVE --format='value(account)')"
LAB_SUFFIX="$(date +%s)-${RANDOM}"
SERVICE="lab17-events-${LAB_SUFFIX}"
TOPIC="lab17-topic-${LAB_SUFFIX}"
TRIGGER="lab17-trigger-${LAB_SUFFIX}"
REPOSITORY="lab17-images-${LAB_SUFFIX}"
RUNTIME_ACCOUNT="lab17-run-${LAB_SUFFIX}"
TRIGGER_ACCOUNT="lab17-event-${LAB_SUFFIX}"
RUNTIME_EMAIL="${RUNTIME_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
TRIGGER_EMAIL="${TRIGGER_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
REGISTRY="${REGION}-docker.pkg.dev"
IMAGE="${REGISTRY}/${PROJECT_ID}/${REPOSITORY}/receiver:v1"

printf 'Active account: %s\n' "$LEARNER_EMAIL"
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
```

Run each command in order and resolve errors before continuing.

```bash
gcloud services enable run.googleapis.com eventarc.googleapis.com pubsub.googleapis.com \
  artifactregistry.googleapis.com iam.googleapis.com logging.googleapis.com --project="$PROJECT_ID"
gcloud artifacts repositories create "$REPOSITORY" --repository-format=docker \
  --location="$REGION" --project="$PROJECT_ID"
gcloud auth configure-docker "$REGISTRY"
docker build --platform=linux/amd64 --tag "$IMAGE" labs/17-eventarc-pubsub
docker push "$IMAGE"
```

## 2. Deploy the private receiver

Create separate accounts for the runtime and trigger. Grant your user **Service Account User** on each so you can attach them. The handler makes no Google Cloud API calls, so the runtime account needs no additional roles. On the destination service, grant **Cloud Run Invoker** to the trigger account. [Eventarc roles and permissions](https://docs.cloud.google.com/eventarc/docs/roles-permissions)

```bash
gcloud iam service-accounts create "$RUNTIME_ACCOUNT" --project="$PROJECT_ID"
gcloud iam service-accounts create "$TRIGGER_ACCOUNT" --project="$PROJECT_ID"
for account in "$RUNTIME_EMAIL" "$TRIGGER_EMAIL"; do
  gcloud iam service-accounts add-iam-policy-binding "$account" \
    --member="user:${LEARNER_EMAIL}" --role='roles/iam.serviceAccountUser' --project="$PROJECT_ID"
done
gcloud run deploy "$SERVICE" --image="$IMAGE" --service-account="$RUNTIME_EMAIL" \
  --no-allow-unauthenticated --min=0 --max=1 --region="$REGION" --project="$PROJECT_ID"
gcloud run services add-iam-policy-binding "$SERVICE" --member="serviceAccount:${TRIGGER_EMAIL}" \
  --role='roles/run.invoker' --region="$REGION" --project="$PROJECT_ID"
```

## 3. Create the trigger and publish a message

Create the topic and use it as the trigger’s transport topic. Create the trigger in the same region as the destination service. Check the trigger under **Eventarc > Triggers** and wait until it is ready before publishing. A new trigger can take up to two minutes to propagate. If the first trigger creation fails while Google provisions the Eventarc service agent, wait briefly and retry. [Route Pub/Sub events](https://docs.cloud.google.com/eventarc/standard/docs/run/route-trigger-cloud-pubsub)

```bash
gcloud pubsub topics create "$TOPIC" --project="$PROJECT_ID"
gcloud eventarc triggers create "$TRIGGER" --location="$REGION" --project="$PROJECT_ID" \
  --destination-run-service="$SERVICE" --destination-run-region="$REGION" \
  --destination-run-path=/ --service-account="$TRIGGER_EMAIL" \
  --event-filters='type=google.cloud.pubsub.topic.v1.messagePublished' \
  --transport-topic="projects/${PROJECT_ID}/topics/${TOPIC}"
gcloud eventarc triggers describe "$TRIGGER" --location="$REGION" --project="$PROJECT_ID"
```

Publish one synthetic message and confirm that a message ID was returned.

```bash
MESSAGE_ID="$(gcloud pubsub topics publish "$TOPIC" --message='Module 17 synthetic event' \
  --project="$PROJECT_ID" --format='value(messageIds[0])')"
printf 'Published message ID: %s\n' "$MESSAGE_ID"
```

## 4. Verify delivery

Find the structured log entry for the returned ID. The `pubsub_received` event confirms the handler reached its acknowledgment path. To verify the HTTP response, check the corresponding request around that timestamp for status `204` in the service’s logs. If the structured entry has yet to arrive, check the trigger’s status and the Invoker grant before publishing another message. [Cloud Run logging](https://docs.cloud.google.com/run/docs/logging) · [Eventarc troubleshooting](https://docs.cloud.google.com/eventarc/docs/troubleshooting)

```bash
gcloud run services logs read "$SERVICE" --region="$REGION" --project="$PROJECT_ID" \
  --log-filter="jsonPayload.event=\"pubsub_received\" AND jsonPayload.message_id=\"${MESSAGE_ID}\"" \
  --format='json(timestamp,jsonPayload)' --limit=5
```

Eventarc can redeliver events. This handler only writes a log, so a duplicate ID produces another log entry without changing stored data. [Eventarc retries and idempotency](https://docs.cloud.google.com/eventarc/docs/retry-events)

## 5. Clean up

Confirm the variables still identify this lab. Delete the trigger first, then delete the topic, service, image repository, and accounts. Remove the local image tag. If you stopped partway through, delete only resources that were created.

```bash
gcloud eventarc triggers delete "$TRIGGER" --location="$REGION" --project="$PROJECT_ID"
gcloud pubsub topics delete "$TOPIC" --project="$PROJECT_ID"
gcloud run services delete "$SERVICE" --region="$REGION" --project="$PROJECT_ID"
gcloud artifacts repositories delete "$REPOSITORY" --location="$REGION" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$TRIGGER_EMAIL" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$RUNTIME_EMAIL" --project="$PROJECT_ID"
docker image rm "$IMAGE"
```

Verify the trigger and its managed subscription, topic, service, repository, and accounts are gone. Review the learning project’s billing. In your notes, describe which identity called the service and how you matched the event to the published message. Use placeholders for resource names, IDs, and account details.
