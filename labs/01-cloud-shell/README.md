# Lab 01 — Explore Cloud Shell and project context

**Time** 20–30 minutes

**Goal** Identify the active account and project, and see how to inspect CLI help.

Sign in to the Google Cloud console, then select **Activate Cloud Shell**. If you already have access to a training project, select it in the console. You can still inspect your settings if you have no project. [Use Cloud Shell](https://docs.cloud.google.com/shell/docs/using-cloud-shell)

Run these commands one at a time in Cloud Shell:

```bash
gcloud --version
gcloud auth list --filter=status:ACTIVE --format='value(account)'
gcloud config get-value project
gcloud projects describe --help
```

If prompted, authorize Cloud Shell to make calls using your signed-in account. Press `q` if CLI help opens in a pager. An unset project is expected if you haven’t selected one. If you have a training project, substitute its project ID below and verify that the CLI can read it:

```bash
gcloud projects describe YOUR_TRAINING_PROJECT_ID --format='value(projectId)'
```

## Verify

- Explain which command shows the active account and which shows the default project.
- If you ran `describe`, confirm it returns the project ID you intended. If you see a permissions error, check that you selected the lab account and project in the console before retrying.
- In your notes, explain the difference between the signed-in identity and the project targeted by a command. Use placeholders for both values.

## Cleanup

Close Cloud Shell. These commands created no Google Cloud resources to delete. If you used a temporary training environment, end the lab on the training platform.

## Next lab

Before provisioning resources, review the [project and billing guidance](../../docs/roadmap.md#before-provisioning-resources). Then start [Lab 02 — Grant and verify least-privilege access](../02-iam/README.md).
