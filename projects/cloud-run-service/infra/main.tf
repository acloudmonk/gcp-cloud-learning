provider "google" {
  project = var.project_id
}

resource "google_service_account" "runtime" {
  account_id   = var.service_name
  display_name = "Cloud Run capstone runtime"
}

resource "google_service_account_iam_member" "deployer" {
  service_account_id = google_service_account.runtime.name
  role               = "roles/iam.serviceAccountUser"
  member             = "user:${var.learner_email}"
}

resource "google_cloud_run_v2_service" "capstone" {
  name                 = var.service_name
  location             = var.region
  ingress              = "INGRESS_TRAFFIC_ALL"
  invoker_iam_disabled = false
  deletion_protection  = false

  scaling {
    min_instance_count = 0
    max_instance_count = 1
  }

  template {
    service_account = google_service_account.runtime.email

    containers {
      image = var.image
    }
  }

  depends_on = [google_service_account_iam_member.deployer]
}

resource "google_cloud_run_v2_service_iam_member" "invoker" {
  name     = google_cloud_run_v2_service.capstone.name
  location = google_cloud_run_v2_service.capstone.location
  role     = "roles/run.invoker"
  member   = "user:${var.learner_email}"
}

output "service_url" {
  description = "HTTPS URL of the capstone service. Requests require Cloud Run Invoker access."
  value       = google_cloud_run_v2_service.capstone.uri
}
