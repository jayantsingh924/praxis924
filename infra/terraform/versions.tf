# Praxis924 — Terraform: provider + backend pins
# Copyright (c) 2026 Jayant Singh. All Rights Reserved.

terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.40"
    }
  }

  # --- Remote state (STRONGLY recommended; keep state OFF your laptop/git) -----
  # terraform.tfstate holds resource IDs and can hold secrets — never commit it.
  # Create the bucket + lock table ONCE (out-of-band), then uncomment:
  #
  # backend "s3" {
  #   bucket         = "praxis924-tfstate"       # pre-created S3 bucket (versioned)
  #   key            = "prod/terraform.tfstate"
  #   region         = "ap-south-1"
  #   dynamodb_table = "praxis924-tflock"         # pre-created lock table (PK: LockID)
  #   encrypt        = true
  # }
  #
  # Until then Terraform uses LOCAL state (fine for a first try, risky for a team).
}
