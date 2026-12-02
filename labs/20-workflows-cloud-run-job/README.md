# Module 20 — Orchestrate a Cloud Run job with Workflows

**Time** 35–50 minutes

**Goal** Run a batch job from a workflow, verify that the workflow waits for completion, and trace a controlled failure across both services.

This lab reuses the inventory worker from [Module 13](../13-scheduled-cloud-run-job/README.md). The [workflow](workflow.yaml) calls the Cloud Run Jobs connector and waits for its long-running operation. It returns `succeeded` after the job completes successfully. An operation error fails the workflow execution. [Cloud Run job connector](https://docs.cloud.google.com/workflows/docs/reference/googleapis/run/v1/namespaces.jobs/run) · [Connector behavior](https://docs.cloud.google.com/workflows/docs/connectors)

## Before you begin

- Use the repository checkout in Cloud Shell with Bash, Docker, and `gcloud`. Keep the same tab open through cleanup.
- Use a dedicated, billing-enabled learning project where you can enable APIs, manage Artifact Registry, Cloud Run jobs, Workflows, and service accounts, change resource IAM policies, execute a workflow, and read logs. Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). Job executions, workflow steps, and image storage can incur charges. [Workflows pricing](https://cloud.google.com/workflows/pricing) · [Cloud Run pricing](https://cloud.google.com/run/pricing) · [Artifact Registry pricing](https://cloud.google.com/artifact-registry/pricing)

## 1. Confirm your project and push the batch image

From the repository root, replace `YOUR_LEARNING_PROJECT_ID` and run the setup block once. Confirm your project and account. Keep these names if you resume the lab.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
LEARNER_EMAIL="$(gcloud auth list --filter=status:ACTIVE --format='value(account)')"
LAB_SUFFIX="$(date +%s)-${RANDOM}"
JOB="lab20-job-${LAB_SUFFIX}"
WORKFLOW="lab20-flow-${LAB_SUFFIX}"
REPOSITORY="lab20-images-${LAB_SUFFIX}"
JOB_ACCOUNT="lab20-run-${LAB_SUFFIX}"
WORKFLOW_ACCOUNT="lab20-flow-${LAB_SUFFIX}"
JOB_EMAIL="${JOB_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
WORKFLOW_EMAIL="${WORKFLOW_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
REGISTRY="${REGION}-docker.pkg.dev"
IMAGE="${REGISTRY}/${PROJECT_ID}/${REPOSITORY}/inventory:v1"

printf 'Active account: %s\n' "$LEARNER_EMAIL"
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
```

Run the commands in order and resolve errors before proceeding. The local worker should report three item types and ten total units.

```bash
gcloud services enable workflows.googleapis.com run.googleapis.com \
  artifactregistry.googleapis.com iam.googleapis.com logging.googleapis.com --project="$PROJECT_ID"
gcloud artifacts repositories create "$REPOSITORY" --repository-format=docker \
  --location="$REGION" --project="$PROJECT_ID"
gcloud auth configure-docker "$REGISTRY"
docker build --platform=linux/amd64 --tag "$IMAGE" labs/13-scheduled-cloud-run-job
docker run --rm --network none "$IMAGE"
docker push "$IMAGE"
```

## 2. Create the job and deploy the workflow

Create separate accounts for the worker and workflow. Give yourself **Service Account User** on the two lab accounts so you can attach them. The worker uses no Google Cloud API calls and needs no additional roles.

```bash
gcloud iam service-accounts create "$JOB_ACCOUNT" --project="$PROJECT_ID"
gcloud iam service-accounts create "$WORKFLOW_ACCOUNT" --project="$PROJECT_ID"
for account in "$JOB_EMAIL" "$WORKFLOW_EMAIL"; do
  gcloud iam service-accounts add-iam-policy-binding "$account" \
    --member="user:${LEARNER_EMAIL}" --role='roles/iam.serviceAccountUser' --project="$PROJECT_ID"
done
gcloud run jobs create "$JOB" --image="$IMAGE" --service-account="$JOB_EMAIL" \
  --tasks=1 --task-timeout=60s --max-retries=0 --region="$REGION" --project="$PROJECT_ID"
```

On the lab job, give the workflow account **Cloud Run Invoker** to start executions and **Cloud Run Viewer** to read operation status. Deploy the workflow with the job and region in its revision’s environment variables. The workflow reads its project from `GOOGLE_CLOUD_PROJECT_ID`. [Cloud Run IAM roles](https://docs.cloud.google.com/run/docs/reference/iam/roles) · [Workflows environment variables](https://docs.cloud.google.com/workflows/docs/use-environment-variables)

```bash
for role in roles/run.invoker roles/run.viewer; do
  gcloud run jobs add-iam-policy-binding "$JOB" --member="serviceAccount:${WORKFLOW_EMAIL}" \
    --role="$role" --region="$REGION" --project="$PROJECT_ID"
done
gcloud workflows deploy "$WORKFLOW" --source=labs/20-workflows-cloud-run-job/workflow.yaml \
  --service-account="$WORKFLOW_EMAIL" --set-env-vars="JOB_REGION=${REGION},JOB_NAME=${JOB}" \
  --location="$REGION" --project="$PROJECT_ID"
```

## 3. Execute the workflow and verify the batch result

`gcloud workflows run` waits for the workflow execution to finish. Expect workflow state `SUCCEEDED` and a result containing `status: succeeded`. If a recently added IAM grant has yet to take effect, wait briefly and retry. [Run a workflow](https://docs.cloud.google.com/sdk/gcloud/reference/workflows/run)

```bash
gcloud workflows run "$WORKFLOW" --location="$REGION" --project="$PROJECT_ID"
gcloud run jobs executions list --job="$JOB" --region="$REGION" --project="$PROJECT_ID" --limit=5
gcloud run jobs logs read "$JOB" --region="$REGION" --project="$PROJECT_ID" \
  --log-filter='jsonPayload.event="batch_complete"' --format='json(timestamp,jsonPayload)' --limit=5
```

Match the workflow run time to the successful job execution and confirm the expected inventory totals in the log. If logs have yet to arrive, wait briefly and read them again.

## 4. Observe a controlled failure

For this disposable job, point the container command at a nonexistent local Python module, then run the workflow again. The task exits with a nonzero status. Expect a failed workflow execution and no `succeeded` result. The resource is dedicated to this lab, and you’ll restore its original command after inspecting the failure.

```bash
gcloud run jobs update "$JOB" --command=python --args=-m,lab20_missing_module \
  --region="$REGION" --project="$PROJECT_ID"
gcloud workflows run "$WORKFLOW" --location="$REGION" --project="$PROJECT_ID"
```

Open the failed execution in **Workflows** and find the error at `run_job`. In **Cloud Run > Jobs**, open the failed execution and find the Python error in its task logs. Use the workflow to identify which step failed and the worker logs to identify the cause. [View workflow execution results](https://docs.cloud.google.com/workflows/docs/access-execution-results)

Restore the image defaults, then rerun the workflow and confirm it succeeds.

```bash
gcloud run jobs update "$JOB" --command='' --args='' --region="$REGION" --project="$PROJECT_ID"
gcloud workflows run "$WORKFLOW" --location="$REGION" --project="$PROJECT_ID"
```

## 5. Clean up

Confirm the names identify this lab. Wait for any running executions to finish. Delete the workflow first, then remove the job, image repository, and accounts. If setup stopped partway through, remove only resources that were created.

```bash
gcloud workflows delete "$WORKFLOW" --location="$REGION" --project="$PROJECT_ID"
gcloud run jobs delete "$JOB" --region="$REGION" --project="$PROJECT_ID"
gcloud artifacts repositories delete "$REPOSITORY" --location="$REGION" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$WORKFLOW_EMAIL" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$JOB_EMAIL" --project="$PROJECT_ID"
docker image rm "$IMAGE"
```

Verify that the workflow, job, repository, and accounts are gone. Review billing. In your notes, describe what the workflow result and job logs each confirmed. Use placeholders for project and resource identifiers.
