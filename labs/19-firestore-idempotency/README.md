# Module 19 — Process duplicate events safely with Firestore

**Time** 45–65 minutes for the full lab, or 15–25 minutes for the local emulator exercise

**Goal** Replay the same CloudEvent sequentially and concurrently and verify that each distinct event increments a counter exactly once.

This lab extends the [Module 17 receiver](../17-eventarc-pubsub/README.md). It hashes the CloudEvent’s `(source, id)` into a Firestore document ID. A transaction checks for the receipt, records a new receipt, and increments the counter together. A repeated event finds its receipt and returns `204` without another increment. A failed database operation returns `503` so the caller can retry. [Eventarc retry guidance](https://docs.cloud.google.com/eventarc/docs/retry-events) · [Firestore transactions](https://firebase.google.com/docs/firestore/manage-data/transactions)

The [replay script](replay.py) sends synthetic CloudEvents directly to the receiver so it can control which event IDs repeat. It tests two sequential deliveries, two concurrent deliveries, and the same ID from a different source. The counter should increase by one for each distinct `(source, id)` pair.

## 1. Test with the Firestore emulator

Use Bash, Docker, and Python 3 from the repository root. The emulator and receiver share a dedicated Docker network. Only the receiver is published to localhost. This part uses a synthetic project and runs without a Google Cloud account. [Firestore emulator](https://docs.cloud.google.com/firestore/native/docs/emulator) · [Google Cloud CLI Docker images](https://github.com/GoogleCloudPlatform/cloud-sdk-docker)

```bash
LOCAL_SUFFIX="$(date +%s)-${RANDOM}"
LOCAL_IMAGE="lab19-receiver:${LOCAL_SUFFIX}"
NETWORK="lab19-net-${LOCAL_SUFFIX}"
EMULATOR="lab19-db-${LOCAL_SUFFIX}"
RECEIVER="lab19-app-${LOCAL_SUFFIX}"
EMULATOR_IMAGE='us-docker.pkg.dev/google.com/cloudsdktool/gcr.io/google-cloud-cli:594.0.1-emulators'

docker build --platform=linux/amd64 --file labs/19-firestore-idempotency/Dockerfile --tag "$LOCAL_IMAGE" .
docker network create "$NETWORK"
docker run --detach --rm --name "$EMULATOR" --network "$NETWORK" "$EMULATOR_IMAGE" \
  gcloud emulators firestore start --host-port=0.0.0.0:8080 --project=demo-lab19
docker logs "$EMULATOR"
```

Wait until the emulator says it is running, then start the receiver and run the test. If localhost port `8089` is occupied, change the host port in both commands.

```bash
docker run --detach --rm --name "$RECEIVER" --network "$NETWORK" \
  --publish 127.0.0.1:8089:8080 --env FIRESTORE_EMULATOR_HOST="${EMULATOR}:8080" \
  --env FIRESTORE_PROJECT=demo-lab19 --env 'FIRESTORE_DATABASE=(default)' "$LOCAL_IMAGE"
curl --fail --silent --show-error --retry 5 --retry-all-errors --retry-delay 1 \
  http://127.0.0.1:8089/count
python3 labs/19-firestore-idempotency/replay.py http://127.0.0.1:8089
```

Expect counts of `1`, `2`, and `3` on a fresh emulator. Both duplicate requests return `204`. Check `docker logs "$RECEIVER"` for `receipt_checked` entries with `applied` set to `false`. The verification script generates fresh IDs on each run and checks increments relative to the starting counter.

```bash
docker stop "$RECEIVER" "$EMULATOR"
docker network rm "$NETWORK"
docker image rm "$LOCAL_IMAGE"
```

## 2. Deploy a private Cloud Run receiver

Use Cloud Shell with Bash, Docker, Python 3, and `gcloud`. Choose a dedicated, billing-enabled learning project where you can enable APIs, create a named Firestore database, manage Artifact Registry and Cloud Run, create a runtime account, and change IAM policies. Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). [Firestore pricing](https://cloud.google.com/firestore/pricing) · [Cloud Run pricing](https://cloud.google.com/run/pricing)

From the repository root, replace `YOUR_LEARNING_PROJECT_ID` and run this block once. Confirm your account and project. Keep the generated names if you resume.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
LEARNER_EMAIL="$(gcloud auth list --filter=status:ACTIVE --format='value(account)')"
LAB_SUFFIX="$(date +%s)-${RANDOM}"
DATABASE="lab19-${LAB_SUFFIX}"
SERVICE="lab19-receiver-${LAB_SUFFIX}"
REPOSITORY="lab19-images-${LAB_SUFFIX}"
RUNTIME_ACCOUNT="lab19-run-${LAB_SUFFIX}"
RUNTIME_EMAIL="${RUNTIME_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
REGISTRY="${REGION}-docker.pkg.dev"
IMAGE="${REGISTRY}/${PROJECT_ID}/${REPOSITORY}/receiver:v1"
DB_CONDITION="expression=resource.name==\"projects/${PROJECT_ID}/databases/${DATABASE}\",title=${DATABASE}"

printf 'Active account: %s\n' "$LEARNER_EMAIL"
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
```

Create the database and image repository. Run commands in order and resolve errors before proceeding. [Create and manage Firestore databases](https://docs.cloud.google.com/firestore/native/docs/manage-databases)

```bash
gcloud services enable firestore.googleapis.com run.googleapis.com \
  artifactregistry.googleapis.com iam.googleapis.com --project="$PROJECT_ID"
gcloud firestore databases create --database="$DATABASE" --location="$REGION" \
  --type=firestore-native --edition=standard --project="$PROJECT_ID"
gcloud artifacts repositories create "$REPOSITORY" --repository-format=docker \
  --location="$REGION" --project="$PROJECT_ID"
gcloud auth configure-docker "$REGISTRY"
docker build --platform=linux/amd64 --file labs/19-firestore-idempotency/Dockerfile --tag "$IMAGE" .
docker push "$IMAGE"
```

Grant the runtime account Firestore read and write access using a condition that matches only the named lab database. Give your user permission to attach the account and invoke the private service. Cloud Run provides credentials through the attached identity. [Firestore per-database access](https://docs.cloud.google.com/firestore/native/docs/manage-databases#configure_per-database_access_permissions) · [Cloud Run service identity](https://docs.cloud.google.com/run/docs/configuring/services/service-identity)

```bash
gcloud iam service-accounts create "$RUNTIME_ACCOUNT" --project="$PROJECT_ID"
gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:${RUNTIME_EMAIL}" \
  --role='roles/datastore.user' --condition="$DB_CONDITION"
gcloud iam service-accounts add-iam-policy-binding "$RUNTIME_EMAIL" \
  --member="user:${LEARNER_EMAIL}" --role='roles/iam.serviceAccountUser' --project="$PROJECT_ID"
gcloud run deploy "$SERVICE" --image="$IMAGE" --service-account="$RUNTIME_EMAIL" \
  --set-env-vars="FIRESTORE_PROJECT=${PROJECT_ID},FIRESTORE_DATABASE=${DATABASE}" \
  --no-allow-unauthenticated --min=0 --max=2 --region="$REGION" --project="$PROJECT_ID"
gcloud run services add-iam-policy-binding "$SERVICE" --member="user:${LEARNER_EMAIL}" \
  --role='roles/run.invoker' --region="$REGION" --project="$PROJECT_ID"
```

## 3. Verify the deployed receiver

Start the local proxy in the first Cloud Shell tab. It authenticates as your active Google Cloud user. [Authenticate developers](https://docs.cloud.google.com/run/docs/authenticating/developers)

```bash
gcloud run services proxy "$SERVICE" --port=8089 --region="$REGION" --project="$PROJECT_ID"
```

In a second tab in the same Cloud Shell session, run the replay from the repository root. Expect increments of one after each test. If the receiver returns `503`, check the named database and conditional grant, then retry after IAM has propagated.

```bash
python3 labs/19-firestore-idempotency/replay.py http://127.0.0.1:8089
```

For one successful run on a fresh database, the counter is `3` and the `receipts` collection has three documents. In your notes, explain why the receipt and increment must commit together and why the source is part of the key.

## 4. Clean up

Stop the proxy with **Ctrl+C**. Confirm that the variables still identify your lab. Remove the service and its database IAM grant, then delete the named database, image repository, and runtime account. If you stopped partway through, remove only resources you created.

```bash
gcloud run services delete "$SERVICE" --region="$REGION" --project="$PROJECT_ID"
gcloud projects remove-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:${RUNTIME_EMAIL}" \
  --role='roles/datastore.user' --condition="$DB_CONDITION"
gcloud firestore databases delete --database="$DATABASE" --project="$PROJECT_ID"
gcloud artifacts repositories delete "$REPOSITORY" --location="$REGION" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$RUNTIME_EMAIL" --project="$PROJECT_ID"
docker image rm "$IMAGE"
```

Verify that the lab database, service, repository, and account are gone. Review billing, and use placeholders for project and resource names in any notes you save.
