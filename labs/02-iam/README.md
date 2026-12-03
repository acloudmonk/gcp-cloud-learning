# Lab 02 — Grant and verify least-privilege access

**Time** 35–45 minutes

**Goal** Give a service account read access to one private Cloud Storage bucket. Verify that the account can read an object and that Cloud Storage denies an upload by the same account.

An IAM policy binding associates a **principal** (an identity) with a **role** (a collection of permissions) on a resource. In this lab, your user gets permission to impersonate a single test service account. That service account gets permission to read objects in a single bucket. Impersonation uses short-lived credentials. [IAM overview](https://docs.cloud.google.com/iam/docs/overview) · [Use service account impersonation](https://docs.cloud.google.com/docs/authentication/use-service-account-impersonation)

## Before you begin

- Complete [Lab 01](../01-cloud-shell/README.md). Use Bash in Cloud Shell and keep the same session open for setup, verification, and cleanup.
- Use a dedicated, billing-enabled learning project where you can enable APIs, create a service account and bucket, and edit their IAM policies. If you lack those permissions, use a guided IAM training lab that provides its own project and instructions. [Google Cloud infrastructure training](https://cloud.google.com/learn/training/cloud-infrastructure)
- Review your [project budget and cleanup plan](../../docs/roadmap.md#before-provisioning-resources). This lab creates one regional bucket and uses a tiny synthetic file. Storage and operations can incur charges. [Cloud Storage pricing](https://cloud.google.com/storage/pricing)

## 1. Confirm the project and identity

Replace `YOUR_LEARNING_PROJECT_ID` with your project ID and change `REGION` if needed. Run these commands and confirm the displayed project and email belong to your lab. Check that `auth/impersonate_service_account` is unset so the setup and cleanup commands run as your user. Keep these values in your Cloud Shell session.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
LEARNER_EMAIL="$(gcloud auth list --filter=status:ACTIVE --format='value(account)')"

gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
printf 'Active account: %s\n' "$LEARNER_EMAIL"
gcloud config get-value auth/impersonate_service_account
```

## 2. Create isolated lab resources

Run each block in order. If a setup command fails, resolve the error before proceeding. The suffix gives the bucket and service account fresh names. If bucket creation reports a name collision, pick a new bucket name before uploading anything.

```bash
gcloud services enable iam.googleapis.com iamcredentials.googleapis.com storage.googleapis.com \
  --project="$PROJECT_ID"

LAB_SUFFIX="$(date +%s)-${RANDOM}"
SA_NAME="iam-reader-${LAB_SUFFIX}"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
BUCKET="iam-read-lab-${LAB_SUFFIX}"

gcloud iam service-accounts create "$SA_NAME" \
  --display-name='Module 02 IAM lab reader' --project="$PROJECT_ID"
```

Create the bucket with uniform bucket-level access and public access prevention. Disable soft delete at creation so this disposable bucket and its synthetic content can be removed without a recovery window. Use these settings only for the bucket you create here. [Bucket creation options](https://docs.cloud.google.com/sdk/gcloud/reference/storage/buckets/create)

```bash
gcloud storage buckets create "gs://${BUCKET}" \
  --project="$PROJECT_ID" --location="$REGION" \
  --uniform-bucket-level-access --public-access-prevention --soft-delete-duration=0

SAMPLE_FILE="$(mktemp)"
printf 'Module 02 IAM sample\n' > "$SAMPLE_FILE"
gcloud storage cp "$SAMPLE_FILE" "gs://${BUCKET}/sample.txt" --project="$PROJECT_ID"
```

## 3. Grant the two permissions

Grant your user the Service Account Token Creator role on the new service account. Then grant that service account the Storage Object Viewer role on the lab bucket. The resource named in each command determines the scope of the binding. [Bucket IAM policies](https://docs.cloud.google.com/storage/docs/access-control/using-iam-permissions)

```bash
gcloud iam service-accounts add-iam-policy-binding "$SA_EMAIL" \
  --project="$PROJECT_ID" --member="user:${LEARNER_EMAIL}" \
  --role='roles/iam.serviceAccountTokenCreator'

gcloud storage buckets add-iam-policy-binding "gs://${BUCKET}" \
  --project="$PROJECT_ID" --member="serviceAccount:${SA_EMAIL}" \
  --role='roles/storage.objectViewer'
```

## 4. Verify access as the service account

Read `sample.txt`. The command should print `Module 02 IAM sample`. If it fails immediately after the grant, wait a few minutes and retry. If it still fails, check the service account email, the role on the bucket, and the Token Creator grant on the service account. [IAM access change propagation](https://docs.cloud.google.com/iam/docs/access-change-propagation)

```bash
gcloud storage cat "gs://${BUCKET}/sample.txt" \
  --project="$PROJECT_ID" --impersonate-service-account="$SA_EMAIL"
```

After the read succeeds, attempt an upload to a new object name so you test creation. Expect a permissions error for object creation (`storage.objects.create`). An impersonation error or missing bucket leaves the write test inconclusive. If the upload succeeds, check for broader roles inherited by the service account and remove `write-test.txt` during cleanup. [Cloud Storage IAM permissions](https://docs.cloud.google.com/storage/docs/access-control/iam-permissions)

```bash
gcloud storage cp "$SAMPLE_FILE" "gs://${BUCKET}/write-test.txt" \
  --project="$PROJECT_ID" --impersonate-service-account="$SA_EMAIL"
```

## 5. Clean up

Run these as your own user. Confirm `BUCKET` and `SA_EMAIL` still identify the resources created in this lab. If `write-test.txt` was created, delete it from the lab bucket before deleting the bucket. If setup failed partway through, clean up the resources you successfully created.

```bash
gcloud storage buckets remove-iam-policy-binding "gs://${BUCKET}" \
  --project="$PROJECT_ID" --member="serviceAccount:${SA_EMAIL}" \
  --role='roles/storage.objectViewer'
gcloud storage rm "gs://${BUCKET}/sample.txt" --project="$PROJECT_ID"
gcloud storage buckets delete "gs://${BUCKET}" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$SA_EMAIL" --project="$PROJECT_ID"
rm -- "$SAMPLE_FILE"
```

In the lab project, verify that the bucket and service account are gone from the **Cloud Storage** and **Service Accounts** pages. The enabled APIs can remain available for later labs in this learning project.

In your notes, identify the principal, role, and resource in each binding. Record how the successful read and denied write demonstrated least privilege. Replace your real email, project ID, service account email, and bucket name with placeholders.

## Next lab

Continue to [Lab 03 — Build a VPC and inspect a Compute Engine VM](../03-vpc-compute/README.md).
