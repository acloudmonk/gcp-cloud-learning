provider "google" {
  project = var.project_id
}

resource "google_storage_bucket" "lab" {
  name                        = var.bucket_name
  location                    = var.region
  storage_class               = "STANDARD"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false

  soft_delete_policy {
    retention_duration_seconds = 0
  }
}

output "bucket_name" {
  description = "Name of the bucket managed by this lab."
  value       = google_storage_bucket.lab.name
}
