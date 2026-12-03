# Module 10 — Verify and deploy Cloud Run with GitHub Actions

**Time** 60–90 minutes, including repository setup and the first deployment

**Goal** Check the capstone on a pull request, then run a manual deployment using short-lived Google Cloud credentials.

## Before you begin

- Fork the course repository to your GitHub account, or use a separate copy you administer. Open **Actions** in your copy and enable workflows if prompted. Check that its default branch is `main` and that both course workflow files are present. If you already cloned the course repository, use a separate checkout of your fork for this lab. [Fork and clone a repository](https://docs.github.com/en/pull-requests/how-tos/work-with-forks/fork-a-repo) · [Enable Actions in a fork](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflows-in-forked-repositories)
- Review the [Cloud Run lab](../05-cloud-run/README.md) and [capstone](../../projects/cloud-run-service/README.md). Use Cloud Shell with Bash, Docker, `gcloud`, and the GitHub CLI (`gh`). Sign in with `gh auth login` if needed. Use your own copy to set Actions variables and dispatch the deployment. [Run a workflow manually](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)

## 1. Review a pull request check

Open a practice pull request from a feature branch into `main` in your copy. Double-check the base repository when you open the PR and review the **Checks** tab before merging. The capstone check builds and tests the container and validates the Terraform in Module 07 and the capstone. It uses read-only repository access and needs no Google Cloud setup. [Capstone check workflow](../../.github/workflows/cloud-run-ci.yml)

The [deployment workflow](../../.github/workflows/cloud-run-deploy.yml) runs on manual dispatch from `main`. It builds the same capstone source, pushes a uniquely tagged image to Artifact Registry, and updates a dedicated Cloud Run service. Use the lab service below so you can leave the capstone’s Terraform state and deployment independent.

## 2. Prepare a dedicated deployment target

In Cloud Shell, use the `main` branch of your copy. Use a dedicated, billing-enabled Google Cloud learning project where you can manage Cloud Run, Artifact Registry, service accounts, and Workload Identity Federation. Project and resource identifiers can appear in public Actions logs, so use lab identifiers suitable for sharing. [Billing and cleanup](../../docs/roadmap.md#before-provisioning-resources) · [Cloud Run pricing](https://cloud.google.com/run/pricing) · [Artifact Registry pricing](https://cloud.google.com/artifact-registry/pricing)

From the repository root, replace both placeholders and run this block once. Set `GITHUB_REPO` to the GitHub owner and repository name of your copy, such as `YOUR_GITHUB_USERNAME/gcp-cloud-learning`.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
GITHUB_REPO='YOUR_GITHUB_USERNAME/gcp-cloud-learning'
LAB_SUFFIX="$(date +%s)-${RANDOM}"
SERVICE="lab10-run-${LAB_SUFFIX}"
REPOSITORY="lab10-images-${LAB_SUFFIX}"
RUNTIME_ACCOUNT="lab10-runtime-${LAB_SUFFIX}"
DEPLOYER_ACCOUNT="lab10-deploy-${LAB_SUFFIX}"
RUNTIME_EMAIL="${RUNTIME_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
DEPLOYER_EMAIL="${DEPLOYER_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
REGISTRY="${REGION}-docker.pkg.dev"
BOOTSTRAP_IMAGE="${REGISTRY}/${PROJECT_ID}/${REPOSITORY}/capstone:bootstrap"
POOL="lab10-gh-${LAB_SUFFIX}"
PROVIDER='github'

PROJECT_NUMBER="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"
LEARNER_EMAIL="$(gcloud auth list --filter=status:ACTIVE --format='value(account)')"
REPO_ID="$(gh api "repos/$GITHUB_REPO" --jq '.id')"
OWNER_ID="$(gh api "repos/$GITHUB_REPO" --jq '.owner.id')"
printf 'Cloud project: %s\nCloud account: %s\nGitHub repository: %s\n' \
  "$PROJECT_ID" "$LEARNER_EMAIL" "$GITHUB_REPO"
gh repo view "$GITHUB_REPO" --json nameWithOwner,defaultBranchRef,viewerPermission \
  --jq '{repository: .nameWithOwner, defaultBranch: .defaultBranchRef.name, permission: .viewerPermission}'
```

Confirm that the cloud project and account are for the lab, and that GitHub reports your intended repository, `main`, and `ADMIN` permission. Resolve any errors before provisioning. Run the following blocks one at a time and keep the same values if you resume.

```bash
gcloud services enable run.googleapis.com artifactregistry.googleapis.com iam.googleapis.com \
  iamcredentials.googleapis.com sts.googleapis.com --project="$PROJECT_ID"

gcloud artifacts repositories create "$REPOSITORY" --repository-format=docker \
  --immutable-tags --location="$REGION" --project="$PROJECT_ID"
gcloud auth configure-docker "$REGISTRY"
docker build --platform=linux/amd64 --tag "$BOOTSTRAP_IMAGE" projects/cloud-run-service
docker push "$BOOTSTRAP_IMAGE"
```

Use a dedicated runtime account with no project roles. Bootstrap the private service as your user. The workflow will be permitted to update only this existing service. [Cloud Run deployment permissions](https://docs.cloud.google.com/run/docs/reference/iam/roles#deployment_permissions)

```bash
gcloud iam service-accounts create "$RUNTIME_ACCOUNT" --project="$PROJECT_ID"
gcloud iam service-accounts create "$DEPLOYER_ACCOUNT" --project="$PROJECT_ID"
gcloud iam service-accounts add-iam-policy-binding "$RUNTIME_EMAIL" \
  --member="user:${LEARNER_EMAIL}" --role='roles/iam.serviceAccountUser' --project="$PROJECT_ID"
gcloud run deploy "$SERVICE" --image="$BOOTSTRAP_IMAGE" --service-account="$RUNTIME_EMAIL" \
  --no-allow-unauthenticated --min=0 --max=1 --region="$REGION" --project="$PROJECT_ID"
gcloud run services add-iam-policy-binding "$SERVICE" --member="user:${LEARNER_EMAIL}" \
  --role='roles/run.invoker' --region="$REGION" --project="$PROJECT_ID"
```

## 3. Set up keyless deployment

The identity provider accepts tokens from the selected GitHub repository and owner IDs, this deployment workflow, `main`, and a manual dispatch. The deployer account gets only the roles needed on the lab image repository, Cloud Run service, and runtime account. Google exchanges a GitHub OpenID Connect token for short-lived credentials. [Google Cloud federation setup](https://docs.cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines) · [GitHub OIDC claims](https://docs.github.com/en/actions/reference/security/oidc)

```bash
WIF_PROVIDER="projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${POOL}/providers/${PROVIDER}"
PRINCIPAL_SET="principalSet://iam.googleapis.com/projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${POOL}/attribute.repository_id/${REPO_ID}"
WORKFLOW_REF="${GITHUB_REPO}/.github/workflows/cloud-run-deploy.yml@refs/heads/main"
CONDITION="assertion.repository_owner_id == '${OWNER_ID}' && assertion.repository_id == '${REPO_ID}' && assertion.ref == 'refs/heads/main' && assertion.workflow_ref == '${WORKFLOW_REF}' && assertion.event_name == 'workflow_dispatch'"

gcloud iam workload-identity-pools create "$POOL" --location=global \
  --display-name='Module 10 GitHub Actions' --project="$PROJECT_ID"
gcloud iam workload-identity-pools providers create-oidc "$PROVIDER" --location=global \
  --workload-identity-pool="$POOL" --project="$PROJECT_ID" \
  --issuer-uri='https://token.actions.githubusercontent.com' \
  --attribute-mapping='google.subject=assertion.sub,attribute.repository_id=assertion.repository_id' \
  --attribute-condition="$CONDITION"
gcloud iam service-accounts add-iam-policy-binding "$DEPLOYER_EMAIL" --member="$PRINCIPAL_SET" \
  --role='roles/iam.workloadIdentityUser' --project="$PROJECT_ID"
```

```bash
DEPLOYER_MEMBER="serviceAccount:${DEPLOYER_EMAIL}"
gcloud artifacts repositories add-iam-policy-binding "$REPOSITORY" --location="$REGION" \
  --member="$DEPLOYER_MEMBER" --role='roles/artifactregistry.writer' --project="$PROJECT_ID"
gcloud run services add-iam-policy-binding "$SERVICE" --region="$REGION" \
  --member="$DEPLOYER_MEMBER" --role='roles/run.developer' --project="$PROJECT_ID"
gcloud iam service-accounts add-iam-policy-binding "$RUNTIME_EMAIL" \
  --member="$DEPLOYER_MEMBER" --role='roles/iam.serviceAccountUser' --project="$PROJECT_ID"
```

Set the following non-secret Actions variables on the intended GitHub repository. Their values identify only the dedicated lab resources. Keep generated `gha-creds-*.json` files out of Git. [Google Cloud authentication action](https://github.com/google-github-actions/auth)

```bash
gh variable set LAB10_PROJECT_ID --body "$PROJECT_ID" --repo "$GITHUB_REPO"
gh variable set LAB10_REGION --body "$REGION" --repo "$GITHUB_REPO"
gh variable set LAB10_ARTIFACT_REPOSITORY --body "$REPOSITORY" --repo "$GITHUB_REPO"
gh variable set LAB10_CLOUD_RUN_SERVICE --body "$SERVICE" --repo "$GITHUB_REPO"
gh variable set LAB10_WIF_PROVIDER --body "$WIF_PROVIDER" --repo "$GITHUB_REPO"
gh variable set LAB10_DEPLOYER_SERVICE_ACCOUNT --body "$DEPLOYER_EMAIL" --repo "$GITHUB_REPO"
```

## 4. Run and verify the deployment

```bash
gh workflow run cloud-run-deploy.yml --ref main --repo "$GITHUB_REPO"
```

Open **Actions > Deploy Cloud Run learning service** and review the run. A successful run prints the ready revision. In **Cloud Run > Revisions**, match that revision and check the image tag against the workflow run. Test `/health` through the authenticated local proxy from [Lab 05](../05-cloud-run/README.md#5-verify-access-and-inspect-request-logs). Expect `200` and `{"status": "ok"}`. A direct request without credentials should return `401` or `403`.

If federation fails, check the GitHub owner and repository IDs, workflow path, `main` ref, and mapped principal set. If you just changed IAM, wait for propagation and rerun. Leave failed or partial deployment logs in GitHub Actions and use placeholders in any notes you commit. [IAM access change propagation](https://docs.cloud.google.com/iam/docs/access-change-propagation)

## 5. Clean up

Wait for any deployment run to finish. Verify the repository and lab-specific variable names before removing them. If setup stopped partway through, remove only the values you set and resources you created.

```bash
for variable in LAB10_PROJECT_ID LAB10_REGION LAB10_ARTIFACT_REPOSITORY \
  LAB10_CLOUD_RUN_SERVICE LAB10_WIF_PROVIDER LAB10_DEPLOYER_SERVICE_ACCOUNT; do
  gh variable delete "$variable" --repo "$GITHUB_REPO"
done
```

```bash
gcloud iam workload-identity-pools delete "$POOL" --location=global --project="$PROJECT_ID"
gcloud run services delete "$SERVICE" --region="$REGION" --project="$PROJECT_ID"
gcloud artifacts repositories delete "$REPOSITORY" --location="$REGION" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$DEPLOYER_EMAIL" --project="$PROJECT_ID"
gcloud iam service-accounts delete "$RUNTIME_EMAIL" --project="$PROJECT_ID"
docker image rm "$BOOTSTRAP_IMAGE"
```

Verify the lab service, image repository, active federation pool, and service accounts are gone. Review billing for the learning project.
