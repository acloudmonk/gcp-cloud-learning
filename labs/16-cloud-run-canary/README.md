# Module 16 — Roll back a Cloud Run canary

**Time** 35–50 minutes

**Goal** Deploy a candidate revision at zero traffic, verify it through a revision tag, direct 10% of service traffic to it, then roll back after a controlled server error.

A Cloud Run revision records the deployed image and configuration. The service URL follows the traffic split, while a tagged URL targets a particular revision. This lab uses the [capstone image](../../projects/cloud-run-service/README.md) as the stable revision and the [SLO lab image](../15-cloud-run-slo/README.md) as the candidate. Both serve `/health`. The candidate also has a controlled `503` route for practicing rollback. [Cloud Run revisions](https://docs.cloud.google.com/run/docs/managing/revisions) · [Rollouts and rollbacks](https://docs.cloud.google.com/run/docs/rollouts-rollbacks-traffic-migration)

## Before you begin

- Use the repository checkout in Cloud Shell with Bash, Docker, `gcloud`, `curl`, and `jq`. Run the lab in the same tab so you can reuse the resource names during cleanup.
- Use a dedicated, billing-enabled learning project where you can enable APIs, manage Artifact Registry and Cloud Run, create the runtime service account, change IAM on the lab resources, and view request logs. Review [billing and cleanup](../../docs/roadmap.md#before-provisioning-resources). [Cloud Run pricing](https://cloud.google.com/run/pricing) · [Artifact Registry pricing](https://cloud.google.com/artifact-registry/pricing)

## 1. Confirm your project and build both images

From the repository root, replace `YOUR_LEARNING_PROJECT_ID` and run the setup once. Confirm the active account and project before provisioning. Keep the same names if you resume.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
LEARNER_EMAIL="$(gcloud auth list --filter=status:ACTIVE --format='value(account)')"
LAB_SUFFIX="$(date +%s)-${RANDOM}"
SERVICE="lab16-release-${LAB_SUFFIX}"
REPOSITORY="lab16-images-${LAB_SUFFIX}"
RUNTIME_ACCOUNT="lab16-run-${LAB_SUFFIX}"
RUNTIME_EMAIL="${RUNTIME_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
REGISTRY="${REGION}-docker.pkg.dev"
STABLE_IMAGE="${REGISTRY}/${PROJECT_ID}/${REPOSITORY}/release:stable"
CANARY_IMAGE="${REGISTRY}/${PROJECT_ID}/${REPOSITORY}/release:canary"
STABLE_REVISION="${SERVICE}-stable"
CANARY_REVISION="${SERVICE}-canary"

printf 'Active account: %s\n' "$LEARNER_EMAIL"
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
```

Run each command in order and resolve errors before continuing. Push both images to the dedicated lab repository.

```bash
gcloud services enable run.googleapis.com artifactregistry.googleapis.com iam.googleapis.com \
  logging.googleapis.com --project="$PROJECT_ID"
gcloud artifacts repositories create "$REPOSITORY" --repository-format=docker \
  --location="$REGION" --project="$PROJECT_ID"
gcloud auth configure-docker "$REGISTRY"
docker build --platform=linux/amd64 --tag "$STABLE_IMAGE" projects/cloud-run-service
docker build --platform=linux/amd64 --file labs/15-cloud-run-slo/Dockerfile --tag "$CANARY_IMAGE" .
docker push "$STABLE_IMAGE"
docker push "$CANARY_IMAGE"
```

## 2. Deploy stable and preview the candidate

Create the lab runtime account and give your user permission to attach it. The app needs no Google Cloud API permissions. Deploy the stable revision with authentication required and grant yourself Invoker on the service. Set a maximum of one instance per revision so both revisions have capacity during the split. [Cloud Run scaling limits](https://docs.cloud.google.com/run/docs/configuring/max-instances)

```bash
gcloud iam service-accounts create "$RUNTIME_ACCOUNT" --project="$PROJECT_ID"
gcloud iam service-accounts add-iam-policy-binding "$RUNTIME_EMAIL" \
  --member="user:${LEARNER_EMAIL}" --role='roles/iam.serviceAccountUser' --project="$PROJECT_ID"
gcloud run deploy "$SERVICE" --image="$STABLE_IMAGE" --service-account="$RUNTIME_EMAIL" \
  --revision-suffix=stable --tag=stable --no-allow-unauthenticated \
  --min=0 --max-instances=1 --region="$REGION" --project="$PROJECT_ID"
gcloud run services add-iam-policy-binding "$SERVICE" --member="user:${LEARNER_EMAIL}" \
  --role='roles/run.invoker' --region="$REGION" --project="$PROJECT_ID"
```

Deploy the candidate with `--no-traffic` and tag it `canary`. Check that stable still receives 100% of service traffic. A zero-percent revision can still receive requests through its tag. [Deploy a tagged revision](https://docs.cloud.google.com/run/docs/rollouts-rollbacks-traffic-migration)

```bash
gcloud run deploy "$SERVICE" --image="$CANARY_IMAGE" --service-account="$RUNTIME_EMAIL" \
  --revision-suffix=canary --tag=canary --no-traffic --max-instances=1 \
  --region="$REGION" --project="$PROJECT_ID"
gcloud run services describe "$SERVICE" --region="$REGION" --project="$PROJECT_ID" \
  --format='yaml(status.traffic)'
```

Fetch the two tagged URLs and the service URL. The helper passes a short-lived identity token to `curl` through standard input. Keep shell tracing off. Both tagged health checks should return `200`. [Authenticate developer requests](https://docs.cloud.google.com/run/docs/authenticating/developers)

```bash
SERVICE_STATUS="$(gcloud run services describe "$SERVICE" --region="$REGION" \
  --project="$PROJECT_ID" --format=json)"
STABLE_URL="$(jq -er '.status.traffic[] | select(.tag == "stable") | .url' <<< "$SERVICE_STATUS")"
CANARY_URL="$(jq -er '.status.traffic[] | select(.tag == "canary") | .url' <<< "$SERVICE_STATUS")"
SERVICE_URL="$(jq -er '.status.url' <<< "$SERVICE_STATUS")"

request_status() {
  local identity_token
  identity_token="$(gcloud auth print-identity-token)" || return
  printf 'header = "Authorization: Bearer %s"\n' "$identity_token" \
    | curl --config - --silent --show-error --max-time 30 --output /dev/null \
      --write-out '%{http_code}\n' "$1"
}

request_status "${STABLE_URL}/health"
request_status "${CANARY_URL}/health"
```

## 3. Split traffic and roll back

Set a 90/10 split by revision name. Verify the percentages in `status.traffic`. The split applies to the service URL. The two tagged URLs let you test each revision directly.

```bash
gcloud run services update-traffic "$SERVICE" \
  --to-revisions="${STABLE_REVISION}=90,${CANARY_REVISION}=10" \
  --region="$REGION" --project="$PROJECT_ID"
gcloud run services describe "$SERVICE" --region="$REGION" --project="$PROJECT_ID" \
  --format='yaml(status.traffic)'

request_status "${STABLE_URL}/lab-error"
request_status "${CANARY_URL}/lab-error"
```

Expect `404` from stable, which treats the route as unknown, and `503` from the candidate. Treat the candidate server error as the rollback signal for this exercise. Pin 100% of service traffic to stable and remove the canary tag to close its preview route. [Traffic CLI reference](https://docs.cloud.google.com/sdk/gcloud/reference/run/services/update-traffic)

```bash
gcloud run services update-traffic "$SERVICE" --to-revisions="${STABLE_REVISION}=100" \
  --region="$REGION" --project="$PROJECT_ID"
gcloud run services update-traffic "$SERVICE" --remove-tags=canary \
  --region="$REGION" --project="$PROJECT_ID"
gcloud run services describe "$SERVICE" --region="$REGION" --project="$PROJECT_ID" \
  --format='yaml(status.traffic)'

request_status "${SERVICE_URL}/health"
request_status "${SERVICE_URL}/lab-error"
```

Confirm the traffic list shows stable at 100% and the service URL returns `200` for `/health` and `404` for `/lab-error`. Look for the earlier `503` under the candidate revision in request logs. Logs can take a few minutes to arrive. [Cloud Run logging](https://docs.cloud.google.com/run/docs/logging)

```bash
gcloud run services logs read "$SERVICE" --region="$REGION" --project="$PROJECT_ID" \
  --log-filter="resource.labels.revision_name=\"${CANARY_REVISION}\" AND httpRequest.status=503" \
  --limit=5
```

## 4. Clean up

Confirm the variables identify the lab resources. Delete the service, repository, and runtime account, then remove the lab’s local image tags. If setup stopped partway through, delete only the resources that were created.

```bash
gcloud run services delete "$SERVICE" --region="$REGION" --project="$PROJECT_ID"
gcloud artifacts repositories delete "$REPOSITORY" --location="$REGION" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$RUNTIME_EMAIL" --project="$PROJECT_ID"
docker image rm "$STABLE_IMAGE" "$CANARY_IMAGE"
```

Verify that the Cloud Run service, repository, and account are gone, then review billing. In your notes, record the traffic percentages, the rollback signal, and how you verified recovery. Use placeholders for project names, service URLs, and resource identifiers.
