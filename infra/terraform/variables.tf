# Praxis924 — input variables.
# Copyright (c) 2026 Jayant Singh. All Rights Reserved.

variable "project" {
  description = "Name prefix for all resources."
  type        = string
  default     = "praxis924"
}

variable "region" {
  description = "AWS region. Defaults to the region the live production box runs in (see docs/ops/ec2-server-inventory.md)."
  type        = string
  default     = "eu-north-1"
}

variable "availability_zone" {
  description = "AZ for the instance + its data EBS (they MUST share an AZ)."
  type        = string
  default     = "eu-north-1b"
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
  description = "Pin a specific AMI id. Empty ('') = look up the latest Ubuntu LTS (see ubuntu_lts) for the chosen architecture."
  type        = string
  default     = ""
}

# The AMI name filter needs BOTH the codename and the number, and a mismatched pair
# ("noble" + "26.04") returns NO AMI silently rather than erroring. So take only the
# version as input and derive the codename from it (see local.ubuntu_codename in
# main.tf) — that makes the mismatch unrepresentable instead of merely discouraged.
variable "ubuntu_lts" {
  description = "Ubuntu LTS version for the AMI lookup. The codename is derived, so the two can never drift apart. Prod runs 26.04."
  type        = string
  default     = "26.04"

  validation {
    condition     = contains(["24.04", "26.04"], var.ubuntu_lts)
    error_message = "ubuntu_lts must be '24.04' (noble) or '26.04' (resolute). To use another release, add it to local.ubuntu_codenames in main.tf too."
  }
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
  description = "Root EBS size in GiB (OS + Docker images). Matches the live box's 50 GiB; the plan's stated minimum is 25-30."
  type        = number
  default     = 50
}

# NOTE: the live production box has NO separate data volume — its Postgres lives in
# a Docker named volume on the root disk (inventory §4, known issue #4). This module
# deliberately provisions the BETTER layout for a fresh account. Set create_data_volume
# = false to mirror prod's current (riskier) single-disk shape instead.
variable "create_data_volume" {
  description = "Create + attach a dedicated data EBS for Postgres. false = single root disk, like the live box today."
  type        = bool
  default     = true
}

variable "data_volume_size" {
  description = "Data EBS size in GiB — the Postgres/pgvector volume (the crown jewels). Ignored when create_data_volume = false."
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
