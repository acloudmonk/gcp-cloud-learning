# Capstone — Authenticated Cloud Run service

Build a small HTTP service with a `/health` endpoint that returns a fixed response. Work in your learning project and use synthetic inputs throughout.

1. Run the service locally and verify that `/health` returns HTTP 200.
2. Build a container image, store it in Artifact Registry, and deploy it to Cloud Run with authentication required. Grant `roles/run.invoker` on the service to the intended test identity. Use an attached runtime service account with only the permissions your code needs.
3. Invoke the deployed service as the intended identity and confirm HTTP 200. Send an unauthenticated request and confirm it fails. Keep any identity token used for testing out of files and logs.
4. Find a request in Cloud Logging. Record which fields helped you verify the result, using sanitized examples.
5. Delete the service and lab-created images or dedicated repository. Remove any lab-created build artifacts, IAM bindings, or service account still present. Verify cleanup in the learning project and review billing for unexpected usage.

Keep the application and container build instructions in this directory. When you add Terraform, use an `infra/` subdirectory and commit its source and provider lock file. Update this README with the architecture, prerequisites, deployment, verification, and cleanup steps. [Cloud Run authentication overview](https://docs.cloud.google.com/run/docs/authenticating/overview)
