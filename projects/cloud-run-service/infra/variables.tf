variable "project_id" {
  description = "ID of the dedicated Google Cloud learning project."
  type        = string
}

variable "region" {
  description = "Region of the service and its Artifact Registry repository."
  type        = string
}

variable "service_name" {
  description = "Unique name for the service and its dedicated runtime service account."
  type        = string
}

variable "image" {
  description = "Artifact Registry image reference with an immutable tag."
  type        = string
}

variable "learner_email" {
  description = "Email of the Google Cloud user deploying and invoking the capstone service."
  type        = string
}
