# Praxis924 — Terraform: input variables
# Copyright (c) 2026 Jayant Singh. All Rights Reserved.

variable "region" {
  description = "AWS region to deploy into."
  type        = string
  default     = "ap-south-1"
}

variable "project" {
  description = "Name prefix / tag applied to all resources."
  type        = string
  default     = "praxis924"
}

variable "instance_type" {
  description = "EC2 instance type. t4g.small (ARM) preferred; t3.small (x86) fallback. Avoid *.micro — 1 GiB is too tight for on-box builds (see docs/11)."
  type        = string
  default     = "t4g.small"
}

variable "instance_architecture" {
  description = "CPU arch of the AMI — must match instance_type. 'arm64' for t4g.*, 'amd64' for t3.*/t3a.*."
  type        = string
  default     = "arm64"

  validation {
    condition     = contains(["arm64", "amd64"], var.instance_architecture)
    error_message = "instance_architecture must be 'arm64' or 'amd64'."
  }
}

variable "key_name" {
  description = "Name of an EXISTING EC2 key pair for SSH access (create it in the console/CLI first)."
  type        = string
}

variable "allowed_ssh_cidr" {
  description = "CIDR allowed to SSH (port 22). Set to YOUR IP as x.x.x.x/32 — never 0.0.0.0/0."
  type        = string
}

variable "root_volume_size" {
  description = "Root EBS size in GiB (OS + Docker images/build cache)."
  type        = number
  default     = 30
}

variable "data_volume_size" {
  description = "Separate persistent EBS size in GiB for Docker volumes (Postgres/Redis data). Survives instance replacement."
  type        = number
  default     = 20
}

variable "swap_size_gb" {
  description = "Swapfile size in GiB configured on first boot (docs/11 recommends 2-4 on a 2 GiB box)."
  type        = number
  default     = 4
}

variable "repo_url" {
  description = "Git URL the server clones/pulls from (must be readable by the box — use a public HTTPS URL, or attach a deploy key out-of-band and use the SSH URL)."
  type        = string
}

variable "domain" {
  description = "Primary domain, e.g. praxis924.com. Written into the Nginx server_name (TLS via certbot is a manual post-step)."
  type        = string
  default     = ""
}
