# Module 08 — Authenticated Cloud Run capstone

**Time** 60–90 minutes, including deployment, verification, and cleanup

**Goal** Build a containerized JSON service, deploy it with Terraform, verify IAM access, diagnose an HTTP error in Cloud Logging, and remove the resources you created.

## Architecture

Docker packages `app.py` into a Linux image. Artifact Registry stores it under an immutable tag. Terraform deploys the image to Cloud Run, creates a dedicated runtime service account, and grants your user access to invoke the service. Cloud Run records requests in Cloud Logging. The app serves `GET /health` and returns a JSON `404` for other paths. [Cloud Run container contract](https://docs.cloud.google.com/run/docs/container-contract) · [Cloud Run access control](https://docs.cloud.google.com/run/docs/securing/managing-access)

## Before you begin

- Review [Lab 05](../../labs/05-cloud-run/README.md) for Cloud Run and [Lab 07](../../labs/07-terraform/README.md) for Terraform. Use this checkout in Cloud Shell with Bash, Docker, and Terraform. Run `terraform version` and install Terraform if needed. Authorize Cloud Shell when prompted. [Install Terraform](https://docs.cloud.google.com/docs/terraform/install-configure-terraform) · [Terraform authentication](https://docs.cloud.google.com/docs/terraform/authentication)
- Use a dedicated, billing-enabled learning project where you can enable APIs, manage Artifact Registry, Cloud Run and service accounts, update the lab resources’ IAM policies, and view request logs. Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). [Cloud Run pricing](https://cloud.google.com/run/pricing) · [Artifact Registry pricing](https://cloud.google.com/artifact-registry/pricing)

## 1. Set project variables and test the container

From the repository root, replace `YOUR_LEARNING_PROJECT_ID` and run the setup block once. Keep the shell open and verify the displayed account and project before creating cloud resources. Reuse the same names if you resume.

```bash
cd projects/cloud-run-service

PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
LEARNER_EMAIL="$(gcloud auth list --filter=status:ACTIVE --format='value(account)')"
LAB_SUFFIX="$(date +%s)-${RANDOM}"
SERVICE="lab08-${LAB_SUFFIX}"
REPOSITORY="lab08-images-${LAB_SUFFIX}"
REGISTRY="${REGION}-docker.pkg.dev"
IMAGE="${REGISTRY}/${PROJECT_ID}/${REPOSITORY}/capstone:v1"

printf 'Active account: %s\n' "$LEARNER_EMAIL"
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
```

Build and run the image locally before pushing it. Expect HTTP `200` with `{"status": "ok"}`. Resolve any build or health-check error before moving on.

```bash
docker build --platform=linux/amd64 --tag "$IMAGE" .
docker run --detach --rm --name "$SERVICE" --publish 127.0.0.1:8080:8080 "$IMAGE"
curl --fail --silent --show-error --include --retry 3 --retry-connrefused \
  http://127.0.0.1:8080/health
docker stop "$SERVICE"
```

## 2. Push the image to Artifact Registry

Create a dedicated repository. An immutable tag keeps `capstone:v1` tied to the same image throughout the lab. If you rebuild the image after publishing it, choose a new version tag and use that reference in Terraform. [Artifact Registry Docker quickstart](https://docs.cloud.google.com/artifact-registry/docs/docker/store-docker-container-images) · [Repository creation options](https://docs.cloud.google.com/sdk/gcloud/reference/artifacts/repositories/create)

```bash
gcloud services enable artifactregistry.googleapis.com run.googleapis.com \
  iam.googleapis.com logging.googleapis.com --project="$PROJECT_ID"
gcloud artifacts repositories create "$REPOSITORY" --repository-format=docker \
  --immutable-tags --location="$REGION" --project="$PROJECT_ID"
gcloud auth configure-docker "$REGISTRY"
docker push "$IMAGE"
```

Confirm Docker prints an image digest. Keep the image available in the repository until Terraform has destroyed the service.

## 3. Review and apply the Terraform plan

Run the first block only for a fresh deployment. It creates an ignored file containing your local inputs. Keep this file, Terraform state, and saved plans private. If you are resuming, use the existing inputs and state.

```bash
cat > infra/terraform.tfvars <<EOF
project_id    = "$PROJECT_ID"
region        = "$REGION"
service_name  = "$SERVICE"
image         = "$IMAGE"
learner_email = "$LEARNER_EMAIL"
EOF
```

```bash
terraform -chdir=infra init -lockfile=readonly
terraform -chdir=infra fmt -check
terraform -chdir=infra validate
terraform -chdir=infra plan -out=capstone.tfplan
```

On the first run, expect four resources to be added. Review the service and image, the runtime service account, your **Service Account User** grant on that account, and your **Cloud Run Invoker** grant on the service. The runtime account needs no additional roles because the app makes no Google Cloud API calls. Confirm that the Invoker IAM check is enabled before applying. [Service identity](https://docs.cloud.google.com/run/docs/configuring/services/service-identity) · [Developer authentication](https://docs.cloud.google.com/run/docs/authenticating/developers)

```bash
terraform -chdir=infra apply capstone.tfplan
SERVICE_URL="$(terraform -chdir=infra output -raw service_url)"
```

If the apply stops with a permission error for `iam.serviceAccounts.actAs` just after the role was granted, wait a few minutes. Generate and review a fresh plan before retrying so it accounts for any resources already created. [IAM access change propagation](https://docs.cloud.google.com/iam/docs/access-change-propagation)

## 4. Verify IAM and diagnose a failed request

Call the service directly without credentials. Expect HTTP `401` or `403`.

```bash
curl --silent --show-error --max-time 30 --output /dev/null \
  --write-out '%{http_code}\n' "${SERVICE_URL}/health"
```

Start a local proxy that authenticates as your active user. Keep this command running in the first Cloud Shell tab.

```bash
gcloud run services proxy "$SERVICE" --port=8081 --region="$REGION" --project="$PROJECT_ID"
```

From a second terminal tab in the same Cloud Shell session, send two requests through the proxy. `/health` should return `200` with `{"status": "ok"}`. `/missing` should return `404` with `{"error": "not found"}` because the application only serves `/health`.

```bash
curl --silent --show-error --include --max-time 30 http://127.0.0.1:8081/health
curl --silent --show-error --include --max-time 30 http://127.0.0.1:8081/missing
```

Press **Ctrl+C** in the first tab to stop the proxy, then read the successful and failed request logs. If the entries have yet to arrive, wait briefly and rerun the command.

```bash
gcloud run services logs read "$SERVICE" --region="$REGION" --project="$PROJECT_ID" \
  --log-filter='log_id("run.googleapis.com/requests") AND (httpRequest.status=200 OR httpRequest.status=404)' \
  --limit=10 --format='table(timestamp,httpRequest.requestUrl,httpRequest.status)'
```

Match the paths and status codes to the two requests. Explain how the unauthenticated `/health` failure differs from the app’s `/missing` response. [Cloud Run request logs](https://docs.cloud.google.com/run/docs/logging)

## 5. Clean up

Keep the same Terraform inputs and state. Run `terraform destroy`, review the listed deletions, and approve only the capstone resources. If the apply was interrupted, the state tracks resources Terraform already recorded. Check the Console for any capstone resource left behind after cleanup.

```bash
terraform -chdir=infra destroy
terraform -chdir=infra state list
```

Once the service and runtime account are gone, delete the dedicated Artifact Registry repository and remove the lab’s local image tag. If you stopped before Terraform created any resources, remove the repository and local image if you created them. Check the repository name and location before confirming deletion.

```bash
gcloud artifacts repositories delete "$REPOSITORY" --location="$REGION" --project="$PROJECT_ID"
docker image rm "$IMAGE"
```

Verify the Terraform state list is empty and confirm the service, runtime account, and repository are gone in the Console. After confirming cleanup, remove `infra/capstone.tfplan` and `infra/terraform.tfvars` locally if they exist. Review billing for the learning project.

For your capstone notes, record the architecture, the HTTP results, how you diagnosed the `404`, and how you confirmed cleanup. Replace your actual project ID, email, resource names, and URLs with placeholders.

## Finish the core course

Confirm your results with the [core course checklist](../../docs/roadmap.md#core-course-complete). The roadmap also lists optional labs you can pick by topic.
