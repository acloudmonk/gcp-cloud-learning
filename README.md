# Google Cloud Learning

A hands-on path from cloud fundamentals to deploying, operating, and cleaning up a small Google Cloud application. The suggested pace is eight weeks at four to six hours per week. Adjust it as you go.

## Start here

1. [Set up Cloud Shell](#set-up-cloud-shell) and run [Lab 01](labs/01-cloud-shell/README.md). The setup and first lab create no Google Cloud resources.
2. Before Week 2, review the [project and billing guidance](docs/roadmap.md#before-provisioning-resources). Read the [Git and security workflow](CONTRIBUTING.md) before saving lab output.
3. Follow the [weekly plan](docs/roadmap.md#weekly-plan) and complete Labs 02–07 in order. Each week, use the matching [learning resources](docs/resources.md), run the lab, verify your results, and clean up.
4. Finish the core course with the [Week 8 Cloud Run capstone](projects/cloud-run-service/README.md). Use the [core course checklist](docs/roadmap.md#core-course-complete) to confirm you’re done. Then choose any [optional lab](docs/roadmap.md#optional-labs-after-the-capstone) that fits your goals.

## Set up Cloud Shell

In the Google Cloud console, choose **Activate Cloud Shell**. Run these commands in the Cloud Shell terminal. If you already cloned the repository there, use `cd` to open your existing copy. [Use Cloud Shell](https://docs.cloud.google.com/shell/docs/using-cloud-shell)

```bash
cd ~ && git clone https://github.com/acloudmonk/gcp-cloud-learning.git && cd gcp-cloud-learning
```

From the repository root, check your folder, account, and default project. Authorize Cloud Shell if prompted.

```bash
pwd
ls
gcloud auth list --filter=status:ACTIVE --format='value(account)'
gcloud config get-value project
```

You should see `README.md`, `docs`, `labs`, and `projects` in the folder listing. Confirm the email is the account you intend to use. An unset project is fine for Lab 01. For later labs, replace the project placeholder as instructed and make sure it names your learning project before running commands that create resources.

Most labs that create Google Cloud resources use a dedicated billing-enabled learning project. Use a separate project without linked billing for the BigQuery part of Lab 04 and for Module 23. [BigQuery Sandbox setup](https://docs.cloud.google.com/bigquery/docs/sandbox)

## Repository layout

| Path | Contents |
| --- | --- |
| `docs/` | Learning roadmap and resource guide. Add short, sanitized study notes here as you go. |
| `labs/` | Numbered exercises, each with its own README, verification steps, and cleanup instructions. |
| `projects/` | Capstone brief. Keep the project’s application code and infrastructure together here as you build it. |
| `.github/` | Pull request checklist for review, cleanup, and sensitive data. |
| `CONTRIBUTING.md` | Branch and commit workflow, credential handling, and `.gitignore` maintenance. |
| `.gitignore` | Local configuration, credentials, Terraform state and plans, and generated files. |
