# Google Cloud Learning

A hands-on path from cloud fundamentals to deploying, operating, and cleaning up a small Google Cloud application. The suggested pace is eight weeks at four to six hours per week. Adjust it as you go.

## Start here

1. Open the [eight-week roadmap](docs/roadmap.md) and skim the [learning resources](docs/resources.md) for Week 1.
2. Set up Cloud Shell below, then run [Lab 01](labs/01-cloud-shell/README.md). The setup and lab create no Google Cloud resources.
3. Before Week 2, review the [project and billing guidance](docs/roadmap.md#before-provisioning-resources). Read the [Git and security workflow](CONTRIBUTING.md) before saving lab output.
4. Finish the core course with the Week 8 capstone. Then pick an [optional lab](docs/roadmap.md#optional-labs-after-the-capstone) that fits what you want to learn.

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
