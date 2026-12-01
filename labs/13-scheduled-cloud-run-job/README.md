# Module 13 — Schedule a Cloud Run job

**Time** 40–55 minutes

**Goal** Run a small batch container to completion, have Cloud Scheduler start another execution, and verify both executions. The worker calculates totals over synthetic inventory and emits one JSON log entry before it exits.

A Cloud Run job runs a container to completion. Cloud Scheduler sends an authenticated request to the Cloud Run Jobs API to start it. The Scheduler caller and the job’s runtime use separate service accounts. [Create and execute a Cloud Run job](https://docs.cloud.google.com/run/docs/quickstarts/jobs/create-execute) · [Schedule Cloud Run jobs](https://docs.cloud.google.com/run/docs/execute/jobs-on-schedule)

## Before you begin

- Review [Lab 05](../05-cloud-run/README.md) for Docker and Artifact Registry and [Lab 06](../06-pubsub-observability/README.md) for Cloud Logging. Open the checkout in Cloud Shell with Bash and keep the same tab open through cleanup.
- Use a dedicated, billing-enabled learning project. Your user needs permission to enable APIs, manage the lab’s Artifact Registry repository, Cloud Run job and executions, Scheduler job, and service accounts, update their IAM policies, and read logs. Use a region supported by both Cloud Run and Cloud Scheduler, such as `us-central1`.
- Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). The lab creates a schedule, an image repository, and temporary job executions. Remove them when you finish. [Cloud Run pricing](https://cloud.google.com/run/pricing) · [Cloud Scheduler pricing](https://cloud.google.com/scheduler/pricing) · [Artifact Registry pricing](https://cloud.google.com/artifact-registry/pricing)

## 1. Confirm the project and test the worker locally

From the repository root, replace `YOUR_LEARNING_PROJECT_ID` and run this block once. Check that the account and project are the ones you intend to use. Keep these names if you resume.

```bash
cd labs/13-scheduled-cloud-run-job

PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
LEARNER_EMAIL="$(gcloud auth list --filter=status:ACTIVE --format='value(account)')"
LAB_SUFFIX="$(date +%s)-${RANDOM}"
RUN_JOB="lab13-batch-${LAB_SUFFIX}"
SCHEDULE="lab13-schedule-${LAB_SUFFIX}"
REPOSITORY="lab13-images-${LAB_SUFFIX}"
RUNTIME_ACCOUNT="lab13-run-${LAB_SUFFIX}"
TRIGGER_ACCOUNT="lab13-sched-${LAB_SUFFIX}"
RUNTIME_EMAIL="${RUNTIME_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
TRIGGER_EMAIL="${TRIGGER_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
REGISTRY="${REGION}-docker.pkg.dev"
IMAGE="${REGISTRY}/${PROJECT_ID}/${REPOSITORY}/inventory:v1"

printf 'Active account: %s\n' "$LEARNER_EMAIL"
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
```

Build the image and run it locally. Expect one JSON line with `event` set to `batch_complete`, `item_types` set to `3`, and `total_units` set to `10`. The container should exit successfully on its own. Resolve any errors before proceeding.

```bash
docker build --platform=linux/amd64 --tag "$IMAGE" .
docker run --rm --network none "$IMAGE"
```

## 2. Push the image and create the Cloud Run job

```bash
gcloud services enable run.googleapis.com cloudscheduler.googleapis.com \
  artifactregistry.googleapis.com iam.googleapis.com logging.googleapis.com --project="$PROJECT_ID"
gcloud artifacts repositories create "$REPOSITORY" --repository-format=docker \
  --location="$REGION" --project="$PROJECT_ID"
gcloud auth configure-docker "$REGISTRY"
docker push "$IMAGE"
```

Create the runtime and trigger accounts. Grant your user **Service Account User** on these two accounts so you can select them when creating the job and schedule. The runtime account needs no additional roles because the worker makes no Google Cloud API calls. [Cloud Run service identity](https://docs.cloud.google.com/run/docs/configuring/services/service-identity) · [Scheduler target authentication](https://docs.cloud.google.com/scheduler/docs/http-target-auth)

```bash
gcloud iam service-accounts create "$RUNTIME_ACCOUNT" --project="$PROJECT_ID"
gcloud iam service-accounts create "$TRIGGER_ACCOUNT" --project="$PROJECT_ID"
for account in "$RUNTIME_EMAIL" "$TRIGGER_EMAIL"; do
  gcloud iam service-accounts add-iam-policy-binding "$account" \
    --member="user:${LEARNER_EMAIL}" --role='roles/iam.serviceAccountUser' \
    --project="$PROJECT_ID"
done
```

Create the job and execute it once as your user. It runs one task with a one-minute timeout and no task retries. `--wait` makes the CLI wait for that execution to complete. Note the execution name so you can identify the second one later. If an IAM grant has just been added, give it time to take effect before retrying. [Cloud Run job CLI reference](https://docs.cloud.google.com/sdk/gcloud/reference/run/jobs/create)

```bash
gcloud run jobs create "$RUN_JOB" --image="$IMAGE" --service-account="$RUNTIME_EMAIL" \
  --tasks=1 --max-retries=0 --task-timeout=60s --region="$REGION" --project="$PROJECT_ID"
gcloud run jobs execute "$RUN_JOB" --wait --region="$REGION" --project="$PROJECT_ID"
```

## 3. Schedule and trigger an execution

Grant **Cloud Run Invoker** on this one job to the trigger account. Cloud Scheduler uses an OAuth access token for the call to `run.googleapis.com`. This schedule runs at midnight UTC every day while enabled. Use **Run now** from the CLI to test without waiting for midnight. [Run jobs on a schedule](https://docs.cloud.google.com/run/docs/execute/jobs-on-schedule)

```bash
gcloud run jobs add-iam-policy-binding "$RUN_JOB" --member="serviceAccount:${TRIGGER_EMAIL}" \
  --role='roles/run.invoker' --region="$REGION" --project="$PROJECT_ID"

RUN_URI="https://run.googleapis.com/v2/projects/${PROJECT_ID}/locations/${REGION}/jobs/${RUN_JOB}:run"
gcloud scheduler jobs create http "$SCHEDULE" --location="$REGION" --project="$PROJECT_ID" \
  --schedule='0 0 * * *' --time-zone=Etc/UTC --http-method=POST --uri="$RUN_URI" \
  --oauth-service-account-email="$TRIGGER_EMAIL" --max-retry-attempts=0
gcloud scheduler jobs run "$SCHEDULE" --location="$REGION" --project="$PROJECT_ID"
```

## 4. Verify delivery, completion, and logs

In Cloud Scheduler, check the latest attempt. Then list recent executions and verify that a new one completed successfully. Scheduler delivery confirms the request reached the target. The Cloud Run execution status confirms the worker completed. If the latest execution is still running, wait briefly and check again. [Cloud Scheduler overview](https://docs.cloud.google.com/scheduler/docs/overview)

```bash
gcloud scheduler jobs describe "$SCHEDULE" --location="$REGION" --project="$PROJECT_ID" \
  --format='yaml(state,lastAttemptTime,status)'
gcloud run jobs executions list --job="$RUN_JOB" --region="$REGION" --project="$PROJECT_ID" --limit=5
```

Look for a `batch_complete` entry for each successful execution. The worker only summarizes fixed input and writes to its log, so an extra delivery does not change any stored data. [Cloud Run logging](https://docs.cloud.google.com/run/docs/logging)

```bash
gcloud run jobs logs read "$RUN_JOB" --region="$REGION" --project="$PROJECT_ID" \
  --log-filter='jsonPayload.event="batch_complete"' \
  --format='json(timestamp,labels,jsonPayload)' \
  --limit=10
```

Match the execution name in each entry’s labels to the execution list. Expect `3` item types and `10` total units in each payload. If logs have yet to arrive, wait briefly and retry. If the Scheduler attempt returned a permissions error, confirm the OAuth account on the schedule and its Invoker grant on the job. If the request was accepted and the execution failed, inspect that execution’s logs in **Cloud Run > Jobs**.

## 5. Clean up

Confirm the names still refer to your lab. Delete the schedule first to stop future triggers. Wait for any active lab execution to finish, then finish deleting the job, image repository, and accounts. If setup stopped partway through, delete only resources that were created.

```bash
gcloud scheduler jobs delete "$SCHEDULE" --location="$REGION" --project="$PROJECT_ID"
```

```bash
gcloud run jobs delete "$RUN_JOB" --region="$REGION" --project="$PROJECT_ID"
gcloud artifacts repositories delete "$REPOSITORY" --location="$REGION" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$TRIGGER_EMAIL" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$RUNTIME_EMAIL" --project="$PROJECT_ID"
docker image rm "$IMAGE"
```

Verify that the schedule, Cloud Run job, repository, and service accounts are gone. Review billing for the learning project. In your notes, explain which identity made the scheduling request and which one ran the container. Use placeholders for project and resource names.
