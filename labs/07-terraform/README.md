# Lab 07 — Manage a private bucket with Terraform

**Time** 35–45 minutes

**Goal** Use Terraform to plan, create, verify, and destroy a private Cloud Storage bucket.

Terraform compares the desired configuration with the resources it manages. A plan shows proposed changes, and state records which real resources are managed by the configuration. This lab keeps state local. [Basic Terraform commands](https://docs.cloud.google.com/docs/terraform/basic-commands)

## Before you begin

- Complete [Lab 01](../01-cloud-shell/README.md) and review the private bucket in [Lab 04](../04-storage-bigquery/README.md). Use a Bash shell and a checkout of this repository. Run `terraform version` and install Terraform if it is missing. [Install Terraform for Google Cloud](https://docs.cloud.google.com/docs/terraform/install-configure-terraform)
- Use a dedicated, billing-enabled learning project where you can enable the Cloud Storage API and create, inspect, and delete buckets. Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). This lab uses one empty bucket. [Cloud Storage pricing](https://cloud.google.com/storage/pricing)
- In Cloud Shell, authorize your session if prompted. For a local setup, sign in to the Google Cloud CLI and run `gcloud auth application-default login` so Terraform can authenticate as well. [Terraform authentication](https://docs.cloud.google.com/docs/terraform/authentication)

## 1. Set your local inputs

From the repository root, open this lab’s directory and copy the example. If you are resuming the lab, reuse your existing variables and state.

```bash
cd labs/07-terraform
cp -i terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars` with your learning project ID and a globally unique bucket name. Try a lowercase name such as `lab07-bucket-` followed by a random suffix. Keep the example’s placeholders in Git. Use any supported regional location, or keep `US-CENTRAL1`. [Bucket naming rules](https://docs.cloud.google.com/storage/docs/buckets#naming) · [Bucket locations](https://docs.cloud.google.com/storage/docs/locations)

Set `PROJECT_ID` to the same value as `project_id` in your local variables file. Check the account and project before enabling the API.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
gcloud auth list --filter=status:ACTIVE --format='value(account)'
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
```

```bash
gcloud services enable storage.googleapis.com --project="$PROJECT_ID"
```

## 2. Initialize, format, and validate

The files in this directory define the Google provider, three inputs, and a single `google_storage_bucket` resource. The bucket uses uniform bucket-level access and public access prevention. Soft delete is disabled for this disposable bucket, and `force_destroy = false` makes deletion fail if the bucket contains objects. Keep the bucket empty for this lab. [Google provider bucket reference](https://registry.terraform.io/providers/hashicorp/google/latest/docs/resources/storage_bucket)

```bash
terraform init -lockfile=readonly
terraform fmt -check
terraform validate
```

Initialization installs the provider version recorded in `.terraform.lock.hcl`. The lock file is tracked. Keep `.terraform/`, your real `terraform.tfvars`, saved plans, and state files private. [Terraform dependency lock file](https://developer.hashicorp.com/terraform/language/files/dependency-lock) · [Sensitive data in Terraform](https://developer.hashicorp.com/terraform/language/manage-sensitive-data)

## 3. Review and apply the plan

```bash
terraform plan -out=lab07.tfplan
```

On the first run, expect **1 to add, 0 to change, 0 to destroy**. Review the bucket name, location, and access settings. Confirm `project_id` in your local variables matches the project you checked above. If the plan fails, resolve the error and regenerate it. Apply the saved plan only after reviewing it. Terraform uses that plan directly without an approval prompt. [Terraform plan reference](https://developer.hashicorp.com/terraform/cli/commands/plan)

```bash
terraform apply lab07.tfplan
```

If the bucket name is already taken, update your local variables with another name and generate and review a new plan before retrying.

## 4. Verify the bucket

```bash
BUCKET_NAME="$(terraform output -raw bucket_name)"
gcloud storage buckets describe "gs://${BUCKET_NAME}" --project="$PROJECT_ID"
terraform state list
```

Confirm the bucket is in the intended location and that public access prevention is enforced and uniform bucket-level access is enabled. `terraform state list` should show `google_storage_bucket.lab`.

## 5. Destroy and confirm cleanup

Use the same directory, local inputs, and state. Review the proposed deletion before typing `yes`. Expect only the lab bucket to be removed.

```bash
terraform destroy
```

If deletion fails because the bucket contains objects, inspect the bucket and remove only objects you created for this lab before retrying. Keep the state file until you confirm destruction succeeded.

```bash
terraform state list
gcloud storage buckets describe "gs://${BUCKET_NAME}" --project="$PROJECT_ID"
```

Expect an empty state list and a bucket-not-found response. If you are resuming cleanup in another shell, set `PROJECT_ID` and `BUCKET_NAME` to the original lab values first. The saved plan and local variables are no longer needed once cleanup is verified.

```bash
rm -- lab07.tfplan terraform.tfvars
```

In your notes, explain what the configuration, plan, and state each contain. Use placeholders for your project and bucket name.

## Next lab

Return to the repository root in Cloud Shell, then start the [Week 8 Cloud Run capstone](../../projects/cloud-run-service/README.md).
