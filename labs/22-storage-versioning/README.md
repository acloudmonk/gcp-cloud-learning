# Module 22 — Recover an overwritten Cloud Storage object

**Time** 25–35 minutes

**Goal** Replace a synthetic object, recover the original contents using its generation number, and verify a lifecycle rule for older versions.

This lab builds on the [Cloud Storage exercise in Lab 04](../04-storage-bigquery/README.md). A **generation** identifies a particular version of an object’s contents. The **live** generation is what a read of the object name returns. With Object Versioning enabled, replacing the live object keeps the previous generation as a **noncurrent** version. [Object Versioning](https://docs.cloud.google.com/storage/docs/object-versioning)

## Before you begin

- Use the repository checkout in Cloud Shell with Bash and `gcloud`. Run from the repository root and keep the same shell through cleanup.
- Use a dedicated, billing-enabled learning project where you can enable the Cloud Storage API, create and update a bucket, and write, list, read, and delete objects. Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). Cloud Storage charges for stored versions and operations. [Cloud Storage pricing](https://cloud.google.com/storage/pricing)
- Use only synthetic data in the new bucket. This lab disables soft delete on that bucket so cleanup removes it immediately. Soft delete can retain recently deleted objects and buckets for recovery. Object Versioning supports access to previous generations while the bucket exists. [Soft delete](https://docs.cloud.google.com/storage/docs/soft-delete)

## 1. Create a private bucket and enable versioning

Replace `YOUR_LEARNING_PROJECT_ID`, run the first block once, and confirm the project and active account. Keep the generated bucket name if you resume.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
BUCKET_URL="gs://lab22-${PROJECT_ID}-$(date +%s)-${RANDOM}"
OBJECT_URL="${BUCKET_URL}/inventory.csv"

gcloud auth list --filter=status:ACTIVE --format='value(account)'
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
printf 'Lab bucket: %s\n' "$BUCKET_URL"
```

Run the next block after confirming the project. Stop if the bucket creation fails. Expect the bucket description to show that versioning is enabled. Allow at least 30 seconds for the versioning change to take effect before replacing objects. [Enable and check Object Versioning](https://docs.cloud.google.com/storage/docs/using-object-versioning)

```bash
gcloud services enable storage.googleapis.com --project="$PROJECT_ID" &&
gcloud storage buckets create "$BUCKET_URL" --location="$REGION" --project="$PROJECT_ID" \
  --default-storage-class=STANDARD --uniform-bucket-level-access --public-access-prevention \
  --soft-delete-duration=0 &&
gcloud storage buckets update "$BUCKET_URL" --versioning --project="$PROJECT_ID" &&
gcloud storage buckets describe "$BUCKET_URL" --format='default(versioning_enabled)' --project="$PROJECT_ID" &&
sleep 30
```

## 2. Overwrite the object and inspect both generations

Create a synthetic CSV in a temporary directory. Upload it and save the live generation as `ORIGINAL_GENERATION`. The first upload uses a generation-match value of `0`, which requires the object name to have no live version. [Generation preconditions](https://docs.cloud.google.com/storage/docs/request-preconditions)

```bash
LAB_DIR="$(mktemp -d)" &&
DATA_FILE="${LAB_DIR}/inventory.csv" &&
printf 'item,units\nnotebook,10\n' > "$DATA_FILE" &&
gcloud storage cp "$DATA_FILE" "$OBJECT_URL" --if-generation-match=0 --project="$PROJECT_ID" &&
ORIGINAL_GENERATION="$(gcloud storage objects describe "$OBJECT_URL" --raw \
  --format='value(generation)' --project="$PROJECT_ID")" &&
printf 'Original generation: %s\n' "$ORIGINAL_GENERATION"
```

Confirm the generation is a number before continuing. Replace the CSV with a deliberately incorrect count. The write succeeds only if the original generation is still live. Expect a bare object read to show `0` units and the generation-qualified read to show `10`. The version listing should contain two distinct generation numbers. [List and access versioned objects](https://docs.cloud.google.com/storage/docs/using-versioned-objects)

```bash
printf 'item,units\nnotebook,0\n' > "$DATA_FILE" &&
gcloud storage cp "$DATA_FILE" "$OBJECT_URL" \
  --if-generation-match="$ORIGINAL_GENERATION" --project="$PROJECT_ID" &&
OVERWRITE_GENERATION="$(gcloud storage objects describe "$OBJECT_URL" --raw \
  --format='value(generation)' --project="$PROJECT_ID")" &&
gcloud storage ls --all-versions "$OBJECT_URL" --project="$PROJECT_ID" &&
gcloud storage cat "$OBJECT_URL" --project="$PROJECT_ID" &&
gcloud storage cat "${OBJECT_URL}#${ORIGINAL_GENERATION}" --project="$PROJECT_ID"
```

## 3. Restore the original contents

Copy the original generation to the live name. The copy proceeds only if the incorrect generation you just inspected is still live. If you get `412 Precondition Failed`, check the current contents and generation before making another write.

```bash
gcloud storage cp "${OBJECT_URL}#${ORIGINAL_GENERATION}" "${BUCKET_URL}/" \
  --if-generation-match="$OVERWRITE_GENERATION" --project="$PROJECT_ID" &&
gcloud storage cat "$OBJECT_URL" --project="$PROJECT_ID" &&
gcloud storage objects describe "$OBJECT_URL" --raw --format='value(generation)' --project="$PROJECT_ID" &&
gcloud storage ls --all-versions "$OBJECT_URL" --project="$PROJECT_ID"
```

Expect the live CSV to show `10` units and have a new generation number. The listing should now contain three generations, including the original and the incorrect one.

## 4. Set and verify the lifecycle rule

Review [lifecycle.json](lifecycle.json). Its rule deletes a version only after all three conditions hold. The version must be noncurrent, it must have been noncurrent for at least seven days, and at least two newer generations of the same object must exist. Cloud Storage counts the live generation as one of the newer generations. Applying the file replaces the bucket’s lifecycle configuration, so use only the new lab bucket. [Lifecycle conditions](https://docs.cloud.google.com/storage/docs/lifecycle) · [Manage lifecycle rules](https://docs.cloud.google.com/storage/docs/managing-lifecycles)

```bash
gcloud storage buckets update "$BUCKET_URL" \
  --lifecycle-file=labs/22-storage-versioning/lifecycle.json --project="$PROJECT_ID" &&
gcloud storage buckets describe "$BUCKET_URL" --format='default(lifecycle_config)' --project="$PROJECT_ID"
```

Check that the output has the `Delete` action and all three conditions. With the three generations from this lab and no more writes, only the oldest generation can qualify after seven days. The incorrect generation has one newer version, and the restored live version is excluded. Lifecycle actions run asynchronously. Verify the policy now and clean up in the same session.

## 5. Clean up

Confirm the URL matches the disposable bucket that was created successfully in step 1. The recursive command permanently removes every generation and the bucket. Run it only against that exact bucket. If you stopped before creating the local CSV, skip the local file and directory commands. [Recursive Cloud Storage deletion](https://docs.cloud.google.com/sdk/gcloud/reference/storage/rm)

```bash
printf 'Deleting lab bucket %s\n' "$BUCKET_URL"
gcloud storage rm --recursive "${BUCKET_URL}/" --project="$PROJECT_ID"
rm -- "$DATA_FILE"
rmdir -- "$LAB_DIR"
```

After successful deletion, `gcloud storage buckets describe "$BUCKET_URL" --project="$PROJECT_ID"` should report that the bucket does not exist. In your notes, explain why the restored object has a new generation and which version the lifecycle rule would delete first. Use placeholders for project and bucket identifiers.
