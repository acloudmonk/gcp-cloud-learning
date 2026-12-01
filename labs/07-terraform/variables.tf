variable "project_id" {
  description = "ID of the dedicated Google Cloud learning project."
  type        = string
}

variable "bucket_name" {
  description = "Globally unique name of the disposable lab bucket."
  type        = string
}

variable "region" {
  description = "Google Cloud region in which to create the bucket."
  type        = string
  default     = "US-CENTRAL1"
}
