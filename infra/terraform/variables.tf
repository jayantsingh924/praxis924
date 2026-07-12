# Praxis924 — input variables.
# Copyright (c) 2026 Jayant Singh. All Rights Reserved.

variable "project" {
  description = "Name prefix for all resources."
  type        = string
  default     = "praxis924"
}

variable "region" {
  description = "AWS region (put it close to your users)."
  type        = string
  default     = "ap-south-1"
}

variable "availability_zone" {
  description = "AZ for the instance + its data EBS (they MUST share an AZ)."
  type        = string
  default     = "ap-south-1a"
}

variable "instance_type" {
  description = "t4g.small (ARM, preferred) or t3.small (x86 fallback). See the deployment plan; avoid t3.micro (1 GiB is too tight for on-box builds)."
  type        = string
  default     = "t3.small"
}

variable "architecture" {
  description = "CPU arch for the Ubuntu AMI lookup: 'amd64' for t3.*, 'arm64' for t4g.*. Keep it consistent with instance_type."
  type        = string
  default     = "amd64"

  validation {
    condition     = contains(["amd64", "arm64"], var.architecture)
    error_message = "architecture must be 'amd64' or 'arm64'."
  }
}

variable "ami_id" {
  description = "Pin a specific AMI id. Empty ('') = look up the latest Ubuntu 24.04 LTS for the chosen architecture."
  type        = string
  default     = ""
}

variable "key_name" {
  description = "Name of an existing EC2 key pair for SSH. Create it in the target account first."
  type        = string
}

variable "admin_cidr" {
  description = "Your admin IP in CIDR form for SSH (port 22), e.g. 203.0.113.5/32. NEVER 0.0.0.0/0."
  type        = string

  validation {
    condition     = var.admin_cidr != "0.0.0.0/0"
    error_message = "Refusing to open SSH to the world. Use your own /32."
  }
}

variable "root_volume_size" {
  description = "Root EBS size in GiB (OS + Docker images/build). Plan says 25-30 GiB minimum."
  type        = number
  default     = 30
}

variable "data_volume_size" {
  description = "Data EBS size in GiB — the Postgres/pgvector volume (the crown jewels)."
  type        = number
  default     = 20
}

variable "backup_bucket_name" {
  description = "Globally-unique S3 bucket name for off-box DB backups (used by scripts/db-backup-s3.sh)."
  type        = string
}

variable "backup_retention_days" {
  description = "Days to keep backups in S3 before lifecycle expiry."
  type        = number
  default     = 30
}

variable "tags" {
  description = "Tags applied to every resource."
  type        = map(string)
  default = {
    Project   = "praxis924"
    ManagedBy = "terraform"
  }
}
