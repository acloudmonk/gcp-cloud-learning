# Module 21 — Queue authenticated HTTP tasks for Cloud Run

**Time** 35–50 minutes

**Goal** Enqueue a delayed HTTP request, verify that Cloud Tasks authenticates to Cloud Run, and observe how the queue handles a request that keeps failing.

Cloud Tasks dispatches a unit of work to the HTTP endpoint you specify. The queue controls when requests can run, how quickly they are sent, and how failures are retried. This lab uses two existing routes from the [Cloud Run capstone](../../projects/cloud-run-service/README.md). The routes make no data changes, so retrying them is safe. For work that writes data, revisit the duplicate-processing exercise in [Module 19](../19-firestore-idempotency/README.md). [Cloud Tasks overview](https://docs.cloud.google.com/tasks/docs/dual-overview) · [Choose Cloud Tasks or Pub/Sub](https://docs.cloud.google.com/tasks/docs/comp-pub-sub)

## Before you begin

- Use the checkout in Cloud Shell with Bash, Docker, and `gcloud`. Run the commands from the repository root and keep the same shell through cleanup.
- Use a dedicated, billing-enabled learning project. Your account needs permission to enable APIs, manage Artifact Registry, Cloud Run services, Cloud Tasks queues and tasks, and service accounts. It also needs permission to change the lab resources’ IAM policies and read logs.
- Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). Cloud Tasks attempts, Cloud Run requests, image storage, and logging can incur charges. [Cloud Tasks pricing](https://cloud.google.com/tasks/pricing) · [Cloud Run pricing](https://cloud.google.com/run/pricing) · [Artifact Registry pricing](https://cloud.google.com/artifact-registry/pricing)

## 1. Set up the lab

Replace `YOUR_LEARNING_PROJECT_ID` and run this block once. Confirm the account and project. Keep the generated names if you resume.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
LEARNER_EMAIL="$(gcloud auth list --filter=status:ACTIVE --format='value(account)')"
PROJECT_NUMBER="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"
LAB_SUFFIX="$(date +%s)-${RANDOM}"
QUEUE="lab21-queue-${LAB_SUFFIX}"
SERVICE="lab21-run-${LAB_SUFFIX}"
REPOSITORY="lab21-images-${LAB_SUFFIX}"
INVOKER_ACCOUNT="lab21-call-${LAB_SUFFIX}"
RUNTIME_ACCOUNT="lab21-app-${LAB_SUFFIX}"
INVOKER_EMAIL="${INVOKER_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
RUNTIME_EMAIL="${RUNTIME_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
TASKS_AGENT="service-${PROJECT_NUMBER}@gcp-sa-cloudtasks.iam.gserviceaccount.com"
REGISTRY="${REGION}-docker.pkg.dev"
IMAGE="${REGISTRY}/${PROJECT_ID}/${REPOSITORY}/capstone:v1"

printf 'Account: %s\nProject ID: %s\nProject number: %s\n' "$LEARNER_EMAIL" "$PROJECT_ID" "$PROJECT_NUMBER"
```

Resolve errors before moving on. The queue allows one dispatch per second, one concurrent request, and three total attempts per task. The short backoff makes it possible to observe retries during the lab. A log sampling ratio of `1.0` enables logging for every queue operation that supports logging. [Queue limits and retries](https://docs.cloud.google.com/tasks/docs/configuring-queues) · [Queue logging](https://docs.cloud.google.com/tasks/docs/monitor)

```bash
gcloud services enable cloudtasks.googleapis.com run.googleapis.com artifactregistry.googleapis.com \
  iam.googleapis.com logging.googleapis.com --project="$PROJECT_ID"
gcloud tasks queues create "$QUEUE" --location="$REGION" --project="$PROJECT_ID" \
  --max-dispatches-per-second=1 --max-concurrent-dispatches=1 \
  --max-attempts=3 --min-backoff=10s --max-backoff=20s --log-sampling-ratio=1.0
gcloud artifacts repositories create "$REPOSITORY" --repository-format=docker \
  --location="$REGION" --project="$PROJECT_ID"
gcloud auth configure-docker "$REGISTRY"
docker build --platform=linux/amd64 --tag "$IMAGE" projects/cloud-run-service
docker push "$IMAGE"
```

## 2. Deploy the authenticated target

Create one service account for Cloud Run to run as and another for Cloud Tasks to use when calling it. Give yourself **Service Account User** on both so you can deploy the service and configure the task identity. Give the Google-managed Cloud Tasks service agent **Service Account User** on the caller account so it can use that identity for delivery. If Google Cloud has just enabled the API and the agent isn’t visible yet, wait briefly and retry that binding. [Configure authenticated HTTP tasks](https://docs.cloud.google.com/tasks/docs/creating-http-target-tasks)

```bash
gcloud iam service-accounts create "$RUNTIME_ACCOUNT" --project="$PROJECT_ID"
gcloud iam service-accounts create "$INVOKER_ACCOUNT" --project="$PROJECT_ID"
for account in "$RUNTIME_EMAIL" "$INVOKER_EMAIL"; do
  gcloud iam service-accounts add-iam-policy-binding "$account" \
    --member="user:${LEARNER_EMAIL}" --role='roles/iam.serviceAccountUser' --project="$PROJECT_ID"
done
gcloud iam service-accounts add-iam-policy-binding "$INVOKER_EMAIL" \
  --member="serviceAccount:${TASKS_AGENT}" --role='roles/iam.serviceAccountUser' --project="$PROJECT_ID"

gcloud run deploy "$SERVICE" --image="$IMAGE" --service-account="$RUNTIME_EMAIL" \
  --invoker-iam-check --no-allow-unauthenticated --max-instances=1 --region="$REGION" --project="$PROJECT_ID"
gcloud run services add-iam-policy-binding "$SERVICE" \
  --member="serviceAccount:${INVOKER_EMAIL}" --role='roles/run.invoker' \
  --region="$REGION" --project="$PROJECT_ID"
SERVICE_URL="$(gcloud run services describe "$SERVICE" --region="$REGION" --project="$PROJECT_ID" \
  --format='value(status.url)')"
curl --silent --show-error --output /dev/null --write-out '%{http_code}\n' "${SERVICE_URL}/health"
```

Expect the anonymous request to be denied with `401` or `403`. If you get `200`, check the service’s Invoker IAM check and remove any public Invoker grant before proceeding. The task will use an OpenID Connect (OIDC) ID token for the caller account. The request URL includes the path. The token audience is the base Cloud Run service URL. [Cloud Run service-to-service authentication](https://docs.cloud.google.com/run/docs/authenticating/service-to-service)

## 3. Enqueue a delayed request

Schedule a task for two minutes from now, then describe it to see its scheduled time and dispatch count. Before the scheduled time, expect zero dispatches. If you run the describe command after successful delivery, Cloud Tasks might already have removed the task. [HTTP task CLI reference](https://docs.cloud.google.com/sdk/gcloud/reference/tasks/create-http-task)

```bash
TASK_SUFFIX="$(date +%s)-${RANDOM}"
SUCCESS_TASK="${TASK_SUFFIX}-health"
FAILURE_TASK="${TASK_SUFFIX}-missing"
SCHEDULE_TIME="$(date -u -d '+2 minutes' '+%Y-%m-%dT%H:%M:%SZ')"
gcloud tasks create-http-task "$SUCCESS_TASK" --queue="$QUEUE" --method=GET \
  --url="${SERVICE_URL}/health" --schedule-time="$SCHEDULE_TIME" \
  --oidc-service-account-email="$INVOKER_EMAIL" --oidc-token-audience="$SERVICE_URL" \
  --location="$REGION" --project="$PROJECT_ID"
gcloud tasks describe "$SUCCESS_TASK" --queue="$QUEUE" --location="$REGION" --project="$PROJECT_ID" \
  --format='yaml(name,scheduleTime,dispatchCount)'
```

## 4. Observe retries and compare logs

Create a second task to call `/missing`. This route intentionally returns `404`. Cloud Tasks treats non-2xx responses as failed attempts and retries according to the queue settings. In this exercise expect one initial attempt and two retries for the failing task. [HTTP task response handling](https://docs.cloud.google.com/tasks/docs/reference/rest/v2/projects.locations.queues.tasks#HttpRequest)

```bash
gcloud tasks create-http-task "$FAILURE_TASK" --queue="$QUEUE" --method=GET \
  --url="${SERVICE_URL}/missing" --oidc-service-account-email="$INVOKER_EMAIL" \
  --oidc-token-audience="$SERVICE_URL" --location="$REGION" --project="$PROJECT_ID"
```

Once the delayed task is due, give the attempts and logs time to arrive. Use queue logs to match each task name to its dispatch and response entries. In the Cloud Run request logs, look for the `200` on `/health` after the scheduled time and three `404` responses on `/missing`. Compare the attempt timestamps to see the backoff. If the queue logs show authorization failures, check the caller’s Invoker grant, the Cloud Tasks service agent binding, and the token audience before enqueuing a fresh task ID.

```bash
QUEUE_FILTER="resource.type=\"cloud_tasks_queue\" AND resource.labels.queue_id=\"${QUEUE}\" AND resource.labels.location=\"${REGION}\""
RUN_FILTER="resource.type=\"cloud_run_revision\" AND resource.labels.service_name=\"${SERVICE}\" AND log_id(\"run.googleapis.com/requests\") AND (httpRequest.status=200 OR httpRequest.status=404)"
gcloud logging read "$QUEUE_FILTER" --project="$PROJECT_ID" --freshness=30m \
  --limit=30 --format='json(timestamp,jsonPayload)'
gcloud logging read "$RUN_FILTER" --project="$PROJECT_ID" --freshness=30m \
  --limit=20 --format='table(timestamp,httpRequest.requestUrl,httpRequest.status)'
gcloud tasks list --queue="$QUEUE" --location="$REGION" --project="$PROJECT_ID"
```

Expect an empty queue after the successful task is acknowledged and the failed task exhausts its attempts. Use the logs to tell those outcomes apart. If both tasks have left the queue and logs are still missing, allow more time for ingestion and rerun the log commands.

## 5. Clean up

Confirm the names are from this lab. Delete the queue first to remove any remaining tasks and prevent further dispatches. Delete only the resources you created.

```bash
gcloud tasks queues delete "$QUEUE" --location="$REGION" --project="$PROJECT_ID"
gcloud run services delete "$SERVICE" --region="$REGION" --project="$PROJECT_ID"
gcloud artifacts repositories delete "$REPOSITORY" --location="$REGION" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$INVOKER_EMAIL" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$RUNTIME_EMAIL" --project="$PROJECT_ID"
docker image rm "$IMAGE"
```

Verify that the queue, service, repository, and lab accounts are gone. In your notes, explain how you distinguished a completed task from one that exhausted its retries. Use placeholders for resource names and account details.
