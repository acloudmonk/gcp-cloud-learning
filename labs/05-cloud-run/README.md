# Lab 05 — Deploy an authenticated Cloud Run service

**Time** 45–60 minutes

**Goal** Build a container for a small HTTP service, store the image in Artifact Registry, and deploy it to Cloud Run. Verify that your user can reach `/health` and that Cloud Run rejects a request without credentials.

The Dockerfile defines how to package the application. Artifact Registry stores the built image, and a Cloud Run revision runs that image. `app.py` listens on `0.0.0.0` and uses the `PORT` environment variable that Cloud Run provides. [Cloud Run container contract](https://docs.cloud.google.com/run/docs/container-contract)

## Before you begin

- Complete [Lab 01](../01-cloud-shell/README.md) and review the roles and resource scopes in [Lab 02](../02-iam/README.md). Open a checkout of this repository in Cloud Shell. Run the setup commands in one Bash session and keep it open for cleanup. Cloud Shell provides Docker and the Google Cloud CLI. [Artifact Registry quickstart](https://docs.cloud.google.com/artifact-registry/docs/docker/store-docker-container-images)
- Use a dedicated, billing-enabled learning project. Your account needs permission to enable APIs, manage the lab’s Artifact Registry repository, Cloud Run service, and service account, set IAM policies on the latter two, and view Cloud Logging entries. If your access is limited, use a guided Cloud Run lab with its own project and instructions. [Google Cloud infrastructure training](https://cloud.google.com/learn/training/cloud-infrastructure)
- Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). A service that can scale to zero can still incur charges for requests and related usage, and Artifact Registry stores the image until you delete it. [Cloud Run pricing](https://cloud.google.com/run/pricing) · [Artifact Registry pricing](https://cloud.google.com/artifact-registry/pricing)

## 1. Confirm your project and choose names

From the repository root, replace `YOUR_LEARNING_PROJECT_ID` and run the block. Use a region that supports Cloud Run and Artifact Registry. Confirm the displayed account and project before provisioning. Run this block once so the names stay consistent through cleanup.

```bash
cd labs/05-cloud-run

PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
LEARNER_EMAIL="$(gcloud auth list --filter=status:ACTIVE --format='value(account)')"
LAB_SUFFIX="$(date +%s)-${RANDOM}"
SERVICE="lab05-health-${LAB_SUFFIX}"
REPOSITORY="lab05-images-${LAB_SUFFIX}"
RUNTIME_ACCOUNT="lab05-run-${LAB_SUFFIX}"
RUNTIME_EMAIL="${RUNTIME_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
REGISTRY="${REGION}-docker.pkg.dev"
IMAGE="${REGISTRY}/${PROJECT_ID}/${REPOSITORY}/health:v1"

printf 'Active account: %s\n' "$LEARNER_EMAIL"
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
```

## 2. Build and test the container in Cloud Shell

Build a Linux `amd64` image. The build context only includes the Dockerfile and application file. The local container publishes a port on loopback so you can test it from Cloud Shell. If a command fails, fix the error before continuing.

```bash
docker build --platform=linux/amd64 --tag "$IMAGE" .
docker run --detach --rm --name "$SERVICE" --publish 127.0.0.1:8080:8080 "$IMAGE"
curl --fail --silent --show-error --retry 3 --retry-connrefused \
  http://127.0.0.1:8080/health
docker stop "$SERVICE"
```

You should see `ok`. If port `8080` is already in use, change the published host port, the first `8080` after `127.0.0.1`, and use the same port in the `curl` URL. Keep the container port at `8080`.

## 3. Push the image to Artifact Registry

Create a dedicated Docker repository in the same project and region as the service. Configure Docker to use the Google Cloud credential helper for that registry host. [Artifact Registry Docker authentication](https://docs.cloud.google.com/artifact-registry/docs/docker/authentication)

```bash
gcloud services enable artifactregistry.googleapis.com run.googleapis.com \
  iam.googleapis.com logging.googleapis.com --project="$PROJECT_ID"

gcloud artifacts repositories create "$REPOSITORY" --repository-format=docker \
  --location="$REGION" --project="$PROJECT_ID"
gcloud auth configure-docker "$REGISTRY"
docker push "$IMAGE"
```

Confirm the push succeeds and displays a digest. In **Artifact Registry**, you should see the new repository and the `health:v1` image.

## 4. Deploy with authentication required

Create a dedicated runtime service account. This application needs no Google Cloud API calls, so the runtime identity needs no additional roles. Grant your user **Service Account User** on this one account so you can attach it to the service. [Configure a service identity](https://docs.cloud.google.com/run/docs/configuring/services/service-identity)

```bash
gcloud iam service-accounts create "$RUNTIME_ACCOUNT" \
  --display-name='Module 05 Cloud Run runtime' --project="$PROJECT_ID"
gcloud iam service-accounts add-iam-policy-binding "$RUNTIME_EMAIL" \
  --member="user:${LEARNER_EMAIL}" --role='roles/iam.serviceAccountUser' \
  --project="$PROJECT_ID"
```

Deploy the image with the Invoker IAM check enabled and grant **Cloud Run Invoker** on the service to your user. The URL accepts connections from Cloud Shell, and IAM checks who may invoke it. [Deploy a container to Cloud Run](https://docs.cloud.google.com/run/docs/quickstarts/deploy-container) · [Cloud Run access control](https://docs.cloud.google.com/run/docs/securing/managing-access)

```bash
gcloud run deploy "$SERVICE" --image="$IMAGE" --service-account="$RUNTIME_EMAIL" \
  --no-allow-unauthenticated --min=0 --max=1 --region="$REGION" --project="$PROJECT_ID"

gcloud run services add-iam-policy-binding "$SERVICE" \
  --member="user:${LEARNER_EMAIL}" --role='roles/run.invoker' \
  --region="$REGION" --project="$PROJECT_ID"

SERVICE_URL="$(gcloud run services describe "$SERVICE" \
  --region="$REGION" --project="$PROJECT_ID" --format='value(status.url)')"
```

If deployment fails with an `iam.serviceAccounts.actAs` error just after setting the IAM binding, wait a few minutes and retry. [IAM access change propagation](https://docs.cloud.google.com/iam/docs/access-change-propagation)

## 5. Verify access and inspect request logs

First call the service URL without credentials. Expect HTTP `401` or `403`.

```bash
curl --silent --show-error --max-time 30 --output /dev/null \
  --write-out '%{http_code}\n' "${SERVICE_URL}/health"
```

Start a local proxy. It attaches credentials for the active Google Cloud account. Leave this command running while you test the endpoint. [Authenticate developers](https://docs.cloud.google.com/run/docs/authenticating/developers) · [Cloud Run proxy reference](https://docs.cloud.google.com/sdk/gcloud/reference/run/services/proxy)

```bash
gcloud run services proxy "$SERVICE" --port=8081 --region="$REGION" --project="$PROJECT_ID"
```

Open a second terminal tab in the same Cloud Shell session. This request should show HTTP `200` and the body `ok`. If you just granted the role and see a permission error, wait briefly and retry. Stop the proxy with **Ctrl+C** in the first tab when finished.

```bash
curl --fail --silent --show-error --include --max-time 30 http://127.0.0.1:8081/health
```

Back in the first tab, look for the successful request in Cloud Logging. If the logs have yet to arrive, wait briefly and rerun the command. [Cloud Run logging](https://docs.cloud.google.com/run/docs/logging)

```bash
gcloud run services logs read "$SERVICE" --region="$REGION" --project="$PROJECT_ID" \
  --log-filter='log_id("run.googleapis.com/requests") AND httpRequest.status=200' \
  --limit=5
```

## 6. Clean up

Confirm the variables still refer to this lab’s resources. If setup stopped partway through, remove the resources you created. Check each deletion prompt before confirming.

```bash
gcloud run services delete "$SERVICE" --region="$REGION" --project="$PROJECT_ID"
gcloud artifacts repositories delete "$REPOSITORY" --location="$REGION" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$RUNTIME_EMAIL" --project="$PROJECT_ID"
docker image rm "$IMAGE"
```

Verify the service, repository, and service account are gone in the Console. Deleting the dedicated repository removes the pushed image. If the local test container is still running, stop it with `docker stop "$SERVICE"`. The enabled APIs and Docker credential helper can be reused in later labs.

In your notes, explain how the runtime service account differs from the user invoking the service. Record the HTTP status codes you observed and use placeholders for the project, email, image path, and service URL.

## Next lab

Continue to [Lab 06 — Publish a message and observe Pub/Sub](../06-pubsub-observability/README.md).
