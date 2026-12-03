# Module 15 — Measure Cloud Run availability with an SLO

**Time** 40–60 minutes, including time for request metrics to appear

**Goal** Set a 99% availability objective for a private lab service, send successful requests and controlled failures, and interpret the resulting error budget in Cloud Monitoring.

The **service-level indicator** (SLI) is the fraction of eligible requests that return `2xx`. The **service-level objective** (SLO) is at least 99% over a rolling day. The **error budget** is the 1% of eligible requests that can fail over that period. For example, 1,000 eligible requests allow 10 failures. Five failures use half the budget. [Service monitoring concepts](https://docs.cloud.google.com/stackdriver/docs/solutions/slo-monitoring)

## Before you begin

- Review the [Cloud Run capstone](../../projects/cloud-run-service/README.md) and [alerting lab](../14-monitoring-alerts/README.md). Use this checkout in Cloud Shell with Bash, Docker, `gcloud`, and `curl`. Keep the same tab open through cleanup.
- Use a dedicated, billing-enabled learning project where you can enable APIs, manage the lab’s Cloud Run service, Artifact Registry repository, and runtime service account, set their IAM policies, and create and view Monitoring services and SLOs. Review [billing and cleanup](../../docs/roadmap.md#before-provisioning-resources). [Cloud Run pricing](https://cloud.google.com/run/pricing) · [Observability pricing](https://cloud.google.com/products/observability/pricing)

## 1. Deploy the private lab service

From the repository root, replace `YOUR_LEARNING_PROJECT_ID` and run the setup block once. Confirm the displayed account and project before provisioning. The lab image reuses the capstone handler and adds `/lab-error`, which always returns `503`. Use this image only for the disposable exercise.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
LEARNER_EMAIL="$(gcloud auth list --filter=status:ACTIVE --format='value(account)')"
LAB_SUFFIX="$(date +%s)-${RANDOM}"
SERVICE="lab15-slo-${LAB_SUFFIX}"
REPOSITORY="lab15-images-${LAB_SUFFIX}"
RUNTIME_ACCOUNT="lab15-run-${LAB_SUFFIX}"
RUNTIME_EMAIL="${RUNTIME_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
REGISTRY="${REGION}-docker.pkg.dev"
IMAGE="${REGISTRY}/${PROJECT_ID}/${REPOSITORY}/slo-lab:v1"
MONITORING_URL="https://monitoring.googleapis.com/v3/projects/${PROJECT_ID}/services"
MONITORING_SERVICE="monitor-${SERVICE}"
SLO_URL="${MONITORING_URL}/${MONITORING_SERVICE}/serviceLevelObjectives/availability"
SLO_FILE=".local/${SERVICE}-slo.json"

printf 'Active account: %s\n' "$LEARNER_EMAIL"
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
```

Run the following commands in order and resolve errors before proceeding. The Dockerfile uses a restricted build context that includes the lab and capstone source files.

```bash
gcloud services enable run.googleapis.com artifactregistry.googleapis.com \
  iam.googleapis.com monitoring.googleapis.com --project="$PROJECT_ID"
gcloud artifacts repositories create "$REPOSITORY" --repository-format=docker \
  --location="$REGION" --project="$PROJECT_ID"
gcloud auth configure-docker "$REGISTRY"
docker build --platform=linux/amd64 --file labs/15-cloud-run-slo/Dockerfile --tag "$IMAGE" .
docker push "$IMAGE"
```

The runtime account needs no additional roles. Give your user permission to attach this account and invoke this private service.

```bash
gcloud iam service-accounts create "$RUNTIME_ACCOUNT" --project="$PROJECT_ID"
gcloud iam service-accounts add-iam-policy-binding "$RUNTIME_EMAIL" \
  --member="user:${LEARNER_EMAIL}" --role='roles/iam.serviceAccountUser' --project="$PROJECT_ID"
gcloud run deploy "$SERVICE" --image="$IMAGE" --service-account="$RUNTIME_EMAIL" \
  --no-allow-unauthenticated --min=0 --max=1 --region="$REGION" --project="$PROJECT_ID"
gcloud run services add-iam-policy-binding "$SERVICE" --member="user:${LEARNER_EMAIL}" \
  --role='roles/run.invoker' --region="$REGION" --project="$PROJECT_ID"
```

## 2. Create the request-based objective

Open [availability-slo.json](availability-slo.json). Both metric filters select the same project, service, and region. The good count includes `2xx` responses. The eligible total includes `2xx` and `5xx` responses, keeping outcomes such as client errors out of this lab’s calculation. [Cloud Run availability indicators](https://docs.cloud.google.com/stackdriver/docs/solutions/slo-monitoring/sli-metrics/req-resp-metrics#cloud-run)

The helper below supplies a short-lived token to `curl` through standard input. Run it with shell tracing off. The generated policy sits in `.local/`, which Git ignores. [Create a Monitoring service](https://docs.cloud.google.com/monitoring/api/ref_v3/rest/v3/services/create) · [Create an SLO](https://docs.cloud.google.com/monitoring/api/ref_v3/rest/v3/services.serviceLevelObjectives/create)

```bash
monitoring_api() {
  local access_token
  access_token="$(gcloud auth print-access-token)" || return
  printf 'header = "Authorization: Bearer %s"\n' "$access_token" \
    | curl --config - --fail-with-body --silent --show-error "$@"
}

mkdir -p .local
sed -e "s/__PROJECT_ID__/${PROJECT_ID}/g" -e "s/__REGION__/${REGION}/g" \
  -e "s/__SERVICE__/${SERVICE}/g" labs/15-cloud-run-slo/availability-slo.json > "$SLO_FILE"

monitoring_api --header 'Content-Type: application/json' \
  --data "$(printf '{"displayName":"%s","custom":{}}' "$MONITORING_SERVICE")" \
  "${MONITORING_URL}?serviceId=${MONITORING_SERVICE}"
monitoring_api --header 'Content-Type: application/json' --data-binary "@${SLO_FILE}" \
  "${MONITORING_URL}/${MONITORING_SERVICE}/serviceLevelObjectives?serviceLevelObjectiveId=availability"
```

Confirm that both resources were created before sending test traffic. If the Monitoring API reports a permissions error, check the lab project and your Monitoring role.

## 3. Send controlled traffic and read the error budget

Start a local proxy in the first Cloud Shell tab. It authenticates as your active Google Cloud user.

```bash
gcloud run services proxy "$SERVICE" --port=8081 --region="$REGION" --project="$PROJECT_ID"
```

In a second tab in the same Cloud Shell session, run the block once. It sends 99 health checks and two controlled failures. Each request must return the expected status. If the run stops partway through, use actual request counts when interpreting the chart because a retry adds more traffic.

```bash
check_response() {
  local status
  status="$(curl --silent --show-error --max-time 15 --output /dev/null \
    --write-out '%{http_code}' "http://127.0.0.1:8081/$1")" || return
  if [[ "$status" != "$2" ]]; then
    printf 'Expected %s for /%s, got %s\n' "$2" "$1" "$status" >&2
    return 1
  fi
}

(
  for ((request = 1; request <= 99; request++)); do
    check_response health 200 || exit 1
  done
  check_response lab-error 503 && check_response lab-error 503 \
    && printf '%s\n' 'Sent 99 successful requests and 2 controlled failures.'
)
```

In Cloud Monitoring, open **SLOs**, select the lab monitoring service, and inspect the SLI and error budget. Allow a few minutes for request metrics to arrive. For exactly 101 eligible requests, `99 ÷ 101` is about 98.02%, below the 99% target. The two failures exceed the budget of roughly one request for that sample. Other requests in the rolling window can change the chart. [View SLO charts](https://docs.cloud.google.com/monitoring/dashboards/slos)

## 4. Clean up

Stop the proxy with **Ctrl+C** in the first tab. Confirm that the variables identify the lab. Delete its SLO and Monitoring service, then the Cloud Run service, image repository, and runtime account. If setup stopped partway through, remove only resources and files that were created.

```bash
monitoring_api --request DELETE "$SLO_URL"
monitoring_api --request DELETE "${MONITORING_URL}/${MONITORING_SERVICE}"
gcloud run services delete "$SERVICE" --region="$REGION" --project="$PROJECT_ID"
gcloud artifacts repositories delete "$REPOSITORY" --location="$REGION" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$RUNTIME_EMAIL" --project="$PROJECT_ID"
docker image rm "$IMAGE"
rm -- "$SLO_FILE"
```

Verify the SLO and lab services are gone, then review the lab project’s billing. In your notes, record which responses counted, your observed availability, and why the failure count did or did not exceed the budget. Use placeholders for project IDs, service names, and URLs.
