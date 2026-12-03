# Lab 04 — Store an object and query public data

**Time** 30–40 minutes

**Goal** Upload and retrieve a synthetic CSV in Cloud Storage, then use BigQuery Sandbox to summarize public data with SQL and inspect how much data the query processes.

Cloud Storage stores files as objects in buckets. BigQuery runs SQL over tables. The two exercises are independent. For the BigQuery exercise, you’ll query an existing public table directly.

## Before you begin

- Complete [Lab 01](../01-cloud-shell/README.md). Use the same Bash session in Cloud Shell throughout the Cloud Storage exercise.
- For Cloud Storage, use a dedicated, billing-enabled learning project with permission to enable the API and create and delete buckets and objects. Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). The lab creates one bucket with a small object. Storage and operations can incur charges. [Cloud Storage pricing](https://cloud.google.com/storage/pricing)
- For BigQuery Sandbox, follow Google’s sign-up steps and use a separate project without linked billing. Your Cloud Storage project can keep its existing billing configuration. [Try BigQuery using the sandbox](https://docs.cloud.google.com/bigquery/docs/sandbox)

## 1. Confirm the Cloud Storage project

Replace `YOUR_LEARNING_PROJECT_ID` and choose a supported region if needed. Check the active account and project before creating resources. Keep the generated bucket name for cleanup. If bucket creation reports a name conflict, choose a new name and retry the create command before uploading.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
BUCKET="lab04-storage-$(date +%s)-${RANDOM}"

gcloud auth list --filter=status:ACTIVE --format='value(account)'
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
```

## 2. Create a private bucket and upload a synthetic CSV

Run each command in order and resolve errors before continuing. Uniform bucket-level access uses IAM for bucket and object access. Public access prevention blocks public grants. Soft delete is disabled on this disposable bucket so the lab file can be removed immediately. [Cloud Storage CLI quickstart](https://docs.cloud.google.com/storage/docs/discover-object-storage-gcloud) · [Bucket creation flags](https://docs.cloud.google.com/sdk/gcloud/reference/storage/buckets/create)

```bash
gcloud services enable storage.googleapis.com --project="$PROJECT_ID"

gcloud storage buckets create "gs://${BUCKET}" \
  --project="$PROJECT_ID" --location="$REGION" \
  --uniform-bucket-level-access --public-access-prevention --soft-delete-duration=0

WORK_DIR="$(mktemp -d)"
printf '%s\n' 'item,quantity' 'notebook,3' 'pencil,5' > "${WORK_DIR}/inventory.csv"

gcloud storage cp "${WORK_DIR}/inventory.csv" "gs://${BUCKET}/inventory.csv" \
  --project="$PROJECT_ID"
```

## 3. Retrieve and verify the object

```bash
gcloud storage ls "gs://${BUCKET}/" --project="$PROJECT_ID"
gcloud storage cp "gs://${BUCKET}/inventory.csv" "${WORK_DIR}/downloaded.csv" \
  --project="$PROJECT_ID"
cmp "${WORK_DIR}/inventory.csv" "${WORK_DIR}/downloaded.csv" \
  && printf '%s\n' 'The downloaded file matches the original.'
```

The listing should include `inventory.csv`. The comparison should print the success message. If it doesn’t, check the project, object path, and download output.

## 4. Run a query in BigQuery Sandbox

Open BigQuery Studio with your **sandbox project** selected and open a new SQL query. Paste the following GoogleSQL. It adds up recorded occurrences of each name for 2020 across the rows in the public USA Names table. [BigQuery public datasets](https://docs.cloud.google.com/bigquery/public-data) · [USA Names query examples](https://docs.cloud.google.com/bigquery/docs/writing-results)

```sql
SELECT
  name,
  SUM(number) AS total_count
FROM `bigquery-public-data.usa_names.usa_1910_current`
WHERE year = 2020
GROUP BY name
ORDER BY total_count DESC, name
LIMIT 10;
```

1. Before clicking **Run**, check the data processing estimate shown by the query validator. If it reports an error, confirm the table path and sandbox project. [Estimate query costs](https://docs.cloud.google.com/bigquery/docs/best-practices-costs)
2. Run the query and verify that the results show ten names with counts in descending order. Click **Job Information** in the query results and compare **Bytes processed** with the earlier estimate. A cached result can show zero bytes processed. `LIMIT 10` limits the output rows. BigQuery can still scan the columns needed to calculate the ranking. [Cached query results](https://docs.cloud.google.com/bigquery/docs/cached-results) · [Estimate and control costs](https://docs.cloud.google.com/bigquery/docs/best-practices-costs)

## 5. Clean up

Return to Cloud Shell and confirm the variables still refer to this lab’s bucket and temporary directory. If you stopped partway through, remove only the resources and files you created.

```bash
gcloud storage rm "gs://${BUCKET}/inventory.csv" --project="$PROJECT_ID"
gcloud storage buckets delete "gs://${BUCKET}" --project="$PROJECT_ID"
rm -- "${WORK_DIR}/inventory.csv" "${WORK_DIR}/downloaded.csv"
rmdir -- "$WORK_DIR"
```

Confirm the bucket is gone in **Cloud Storage**. The SQL query only reads a public table and creates no dataset or permanent table to delete.

In your notes, explain the difference between a storage object and a BigQuery table, and record the estimate and actual bytes processed. Use placeholders for your project IDs and bucket name.

## Next lab

Continue to [Lab 05 — Deploy an authenticated Cloud Run service](../05-cloud-run/README.md).
