# Praxis924 — Terraform provider/version pins.
# Copyright (c) 2026 Jayant Singh. All Rights Reserved.

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.40"
    }
  }

  # RECOMMENDED for real use: remote state so infra isn't tied to one laptop and
  # so a teammate/CD can plan safely. Local state is the default until you set
  # this up. Create the bucket + lock table ONCE by hand (chicken-and-egg), then
  # uncomment and `terraform init -migrate-state`.
  #
  # backend "s3" {
  #   bucket         = "praxis924-tfstate"
  #   key            = "prod/terraform.tfstate"
  #   region         = "ap-south-1"
  #   dynamodb_table = "praxis924-tflock"
  #   encrypt        = true
  # }
}
