# Module 12 — Rotate a secret in Secret Manager

**Time** 30–40 minutes

**Goal** Grant a service account read access to one secret, verify a replacement version, switch an alias to it, and disable the original version. Keep the values out of terminal output and Git.

A secret is the resource you grant access to. Each version holds a payload. An alias is a name you can move from one version to another. This lab moves the alias `current` after verifying the replacement. In application deployments, a version number lets you tie the secret version to a particular release and roll it back through that release process. [Version aliases](https://docs.cloud.google.com/secret-manager/docs/assign-alias-to-secret-version) · [Secret Manager best practices](https://docs.cloud.google.com/secret-manager/docs/best-practices)

## Before you begin

- Complete [Lab 01](../01-cloud-shell/README.md) and review resource-level IAM in [Lab 02](../02-iam/README.md). Use the same Bash tab in Cloud Shell for the full lab. Check that `openssl version` works.
- Use a dedicated, billing-enabled learning project where you can enable APIs, create and delete secrets and service accounts, manage secret versions, and set both resources’ IAM policies. Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). Secret versions and access operations can incur charges. [Secret Manager pricing](https://cloud.google.com/secret-manager/pricing)
- The lab generates random practice values. Use only those values and keep the generated files in the temporary directory outside the repository.

## 1. Confirm the project and create the lab resources

Replace `YOUR_LEARNING_PROJECT_ID` and run this block once. Confirm the project and account. Check that `auth/impersonate_service_account` is unset so setup and cleanup use your own identity. Keep the same shell variables if you resume the lab.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
LEARNER_EMAIL="$(gcloud auth list --filter=status:ACTIVE --format='value(account)')"
LAB_SUFFIX="$(date +%s)-${RANDOM}"
SECRET_ID="lab12-secret-${LAB_SUFFIX}"
READER_ACCOUNT="lab12-read-${LAB_SUFFIX}"
READER_EMAIL="${READER_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"

printf 'Active account: %s\n' "$LEARNER_EMAIL"
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
gcloud config get-value auth/impersonate_service_account
```

Run each command in order and resolve any error before continuing. The first secret version is `1`. [Create a secret](https://docs.cloud.google.com/secret-manager/docs/create-secret-quickstart)

```bash
gcloud services enable secretmanager.googleapis.com iam.googleapis.com \
  iamcredentials.googleapis.com --project="$PROJECT_ID"

WORK_DIR="$(mktemp -d /tmp/gcp-lab12.XXXXXXXX)"
openssl rand -hex 24 > "${WORK_DIR}/initial.bin"
gcloud secrets create "$SECRET_ID" --replication-policy=automatic \
  --data-file="${WORK_DIR}/initial.bin" --project="$PROJECT_ID"
gcloud secrets update "$SECRET_ID" --update-version-aliases=current=1 --project="$PROJECT_ID"
gcloud iam service-accounts create "$READER_ACCOUNT" \
  --display-name='Module 12 secret reader' --project="$PROJECT_ID"
```

## 2. Grant scoped read access

Grant your user impersonation access on the reader account. Grant the reader **Secret Manager Secret Accessor** on the lab secret. The CLI uses short-lived credentials when impersonating the reader. [Secret Manager access control](https://docs.cloud.google.com/secret-manager/docs/access-control) · [Use service account impersonation](https://docs.cloud.google.com/docs/authentication/use-service-account-impersonation)

```bash
gcloud iam service-accounts add-iam-policy-binding "$READER_EMAIL" \
  --member="user:${LEARNER_EMAIL}" --role='roles/iam.serviceAccountTokenCreator' \
  --project="$PROJECT_ID"
gcloud secrets add-iam-policy-binding "$SECRET_ID" \
  --member="serviceAccount:${READER_EMAIL}" --role='roles/secretmanager.secretAccessor' \
  --project="$PROJECT_ID"
```

Read the alias as the reader and compare the bytes with the original file. `--out-file` writes the payload to a file. `cmp -s` compares the files without printing either value. If IAM was just granted, wait briefly and retry a permission error. Expect the confirmation message before proceeding. [Access a secret version](https://docs.cloud.google.com/secret-manager/docs/access-secret-version)

```bash
gcloud secrets versions access current --secret="$SECRET_ID" --project="$PROJECT_ID" \
  --impersonate-service-account="$READER_EMAIL" --out-file="${WORK_DIR}/initial-read.bin" \
  && cmp -s "${WORK_DIR}/initial.bin" "${WORK_DIR}/initial-read.bin" \
  && printf '%s\n' 'The reader retrieved the original version.'
```

## 3. Verify a replacement, then move the alias

Add a version with a different synthetic value. Save the version number returned by the command. On a fresh lab it is `2`. Verify that this version reads back correctly by number before moving `current`. [Add a secret version](https://docs.cloud.google.com/secret-manager/docs/add-secret-version)

```bash
openssl rand -hex 24 > "${WORK_DIR}/replacement.bin"
VERSION_RESOURCE="$(gcloud secrets versions add "$SECRET_ID" \
  --data-file="${WORK_DIR}/replacement.bin" --project="$PROJECT_ID" --format='value(name)')"
NEW_VERSION="${VERSION_RESOURCE##*/}"
printf 'Replacement version number: %s\n' "$NEW_VERSION"
```

```bash
gcloud secrets versions access "$NEW_VERSION" --secret="$SECRET_ID" --project="$PROJECT_ID" \
  --impersonate-service-account="$READER_EMAIL" --out-file="${WORK_DIR}/candidate-read.bin" \
  && cmp -s "${WORK_DIR}/replacement.bin" "${WORK_DIR}/candidate-read.bin" \
  && printf '%s\n' 'The replacement matches.'
```

After the candidate matches, update `current` and test the same alias the consumer used in step 2. If the new value doesn’t match, resolve the error before disabling version `1`. During this step you can restore the alias to version `1` by setting `current=1` again.

```bash
gcloud secrets update "$SECRET_ID" --update-version-aliases="current=${NEW_VERSION}" \
  --project="$PROJECT_ID" \
  && gcloud secrets versions access current --secret="$SECRET_ID" --project="$PROJECT_ID" \
    --impersonate-service-account="$READER_EMAIL" --out-file="${WORK_DIR}/current-read.bin" \
  && cmp -s "${WORK_DIR}/replacement.bin" "${WORK_DIR}/current-read.bin" \
  && printf '%s\n' 'The alias now points to the replacement.'
```

## 4. Disable the original version

After the alias check succeeds, disable version `1` and verify its state. Disabling prevents access and can be reversed by enabling the version again. [Disable a secret version](https://docs.cloud.google.com/secret-manager/docs/disable-secret-version)

```bash
gcloud secrets versions disable 1 --secret="$SECRET_ID" --project="$PROJECT_ID"
gcloud secrets versions describe 1 --secret="$SECRET_ID" --project="$PROJECT_ID" \
  --format='value(state)'
```

Expect `DISABLED`. An access attempt for version `1` should fail because the version is disabled. It should reach the Secret Manager API as the same reader that verified the alias.

```bash
gcloud secrets versions access 1 --secret="$SECRET_ID" --project="$PROJECT_ID" \
  --impersonate-service-account="$READER_EMAIL" --out-file="${WORK_DIR}/disabled-read.bin"
```

## 5. Clean up

Confirm the variables still identify this lab. Deleting the lab secret removes its versions. Delete the reader account and the named temporary files. If you stopped partway through, delete only the resources and files that were created.

```bash
gcloud secrets delete "$SECRET_ID" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$READER_EMAIL" --project="$PROJECT_ID"
rm -f -- "${WORK_DIR}/initial.bin" "${WORK_DIR}/replacement.bin" \
  "${WORK_DIR}/initial-read.bin" "${WORK_DIR}/candidate-read.bin" \
  "${WORK_DIR}/current-read.bin" "${WORK_DIR}/disabled-read.bin"
rmdir -- "$WORK_DIR"
```

Confirm the lab secret and reader are gone in the Console. In your notes, explain why you tested the candidate before moving the alias and why you disabled the original only after verifying the alias. Use placeholders for identifiers and omit both payloads.
