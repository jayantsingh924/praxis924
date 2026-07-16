# Praxis924 — core infra: EC2 + data EBS + security group + Elastic IP + S3 backups.
# Copyright (c) 2026 Jayant Singh. All Rights Reserved.
#
# This is a SKELETON. Review `terraform plan` carefully before `apply`. There is
# no prior IaC in this repo — the running production box was provisioned by hand
# (docs/plans/aws-ec2-deployment-plan.md). To adopt an EXISTING box/volume into
# this state instead of creating new ones, use `terraform import` (see README).

provider "aws" {
  region = var.region

  default_tags {
    tags = var.tags
  }
}

# ---- Networking: adopt the account's default VPC/subnet (no new VPC here) ----
data "aws_vpc" "default" {
  default = true
}

# `aws_default_subnet` ADOPTS the pre-existing default subnet for the AZ; it does
# not create a new one. Keeps the skeleton minimal (no custom VPC/routing).
resource "aws_default_subnet" "this" {
  availability_zone = var.availability_zone
}

# ---- AMI: latest Ubuntu LTS (var.ubuntu_lts) unless ami_id is pinned ----
# Codename is derived from the version, never supplied separately: the AMI filter needs
# both, and a mismatched pair matches nothing *silently*. One input = no mismatch.
locals {
  ubuntu_codenames = {
    "24.04" = "noble"
    "26.04" = "resolute" # Resolute Raccoon, released 2026-04-23. What prod runs.
  }
  ubuntu_codename = local.ubuntu_codenames[var.ubuntu_lts]
}

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd*/ubuntu-${local.ubuntu_codename}-${var.ubuntu_lts}-${var.architecture}-server-*"]
  }
  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

# ---- Security group: only 22 (admin), 80, 443 are open (per the plan) ----
resource "aws_security_group" "app" {
  name_prefix = "${var.project}-app-"
  description = "Praxis924: SSH from admin only; HTTP/HTTPS from the world. 3000/5432/6379/8000 stay private."
  vpc_id      = data.aws_vpc.default.id

  ingress {
    description = "SSH (admin only)"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.admin_cidr]
  }
  ingress {
    description      = "HTTP"
    from_port        = 80
    to_port          = 80
    protocol         = "tcp"
    cidr_blocks      = ["0.0.0.0/0"]
    ipv6_cidr_blocks = ["::/0"]
  }
  ingress {
    description      = "HTTPS"
    from_port        = 443
    to_port          = 443
    protocol         = "tcp"
    cidr_blocks      = ["0.0.0.0/0"]
    ipv6_cidr_blocks = ["::/0"]
  }
  egress {
    description      = "All outbound"
    from_port        = 0
    to_port          = 0
    protocol         = "-1"
    cidr_blocks      = ["0.0.0.0/0"]
    ipv6_cidr_blocks = ["::/0"]
  }

  lifecycle {
    create_before_destroy = true
  }
}

# ---- IAM: instance role so the box can push backups to S3 WITHOUT keys on disk ----
data "aws_iam_policy_document" "assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "app" {
  name_prefix        = "${var.project}-app-"
  assume_role_policy = data.aws_iam_policy_document.assume.json
}

data "aws_iam_policy_document" "backup_s3" {
  statement {
    sid       = "ListBackupBucket"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.backups.arn]
  }
  statement {
    sid       = "RWBackupObjects"
    actions   = ["s3:GetObject", "s3:PutObject"]
    resources = ["${aws_s3_bucket.backups.arn}/*"]
  }
}

resource "aws_iam_role_policy" "backup_s3" {
  name   = "backup-s3"
  role   = aws_iam_role.app.id
  policy = data.aws_iam_policy_document.backup_s3.json
}

resource "aws_iam_instance_profile" "app" {
  name_prefix = "${var.project}-app-"
  role        = aws_iam_role.app.name
}

# ---- EC2 instance ----
resource "aws_instance" "app" {
  ami                    = var.ami_id != "" ? var.ami_id : data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  availability_zone      = var.availability_zone
  subnet_id              = aws_default_subnet.this.id
  vpc_security_group_ids = [aws_security_group.app.id]
  key_name               = var.key_name
  iam_instance_profile   = aws_iam_instance_profile.app.name
  user_data              = file("${path.module}/user_data.sh")

  root_block_device {
    volume_size = var.root_volume_size
    volume_type = "gp3"
    encrypted   = true
  }

  tags = { Name = "${var.project}-app" }

  # Don't let a newer AMI (from the data lookup) trigger a rebuild of a live box.
  lifecycle {
    ignore_changes = [ami]
  }
}

# ---- Data EBS: the Postgres/pgvector volume. THE CROWN JEWELS. ----
# NOT a mirror of prod: the live box has no data volume (inventory §4). This is the
# layout a fresh account SHOULD get. create_data_volume = false to opt out.
resource "aws_ebs_volume" "data" {
  count = var.create_data_volume ? 1 : 0

  availability_zone = var.availability_zone
  size              = var.data_volume_size
  type              = "gp3"
  encrypted         = true

  tags = { Name = "${var.project}-data" }

  # Hard stop against `terraform destroy` / accidental replacement nuking the DB.
  # To resize later, do it in the console/CLI or temporarily relax this.
  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_volume_attachment" "data" {
  count = var.create_data_volume ? 1 : 0

  device_name                    = "/dev/sdf"
  volume_id                      = aws_ebs_volume.data[0].id
  instance_id                    = aws_instance.app.id
  stop_instance_before_detaching = true

  # NOTE: mounting/formatting is intentionally MANUAL and NOT in user_data.
  # Auto-mkfs would reformat (= wipe) the data volume every time it re-attaches.
  # First-time init only:  sudo mkfs.ext4 /dev/nvme1n1  (verify the device name!)
  # then mount at /opt/praxis924-data and point the Compose pgdata bind there.
}

# ---- Elastic IP: stable public IP for DNS ----
resource "aws_eip" "app" {
  domain   = "vpc"
  instance = aws_instance.app.id

  tags = { Name = "${var.project}-eip" }

  # Guard the IP so a careless destroy doesn't force a DNS change.
  lifecycle {
    prevent_destroy = true
  }
}

# ---- S3: off-box backup bucket (target of scripts/db-backup-s3.sh) ----
resource "aws_s3_bucket" "backups" {
  bucket = var.backup_bucket_name

  # Backups must outlive any single instance/stack. Do not auto-delete.
  lifecycle {
    prevent_destroy = true
  }

  tags = { Name = "${var.project}-backups" }
}

resource "aws_s3_bucket_versioning" "backups" {
  bucket = aws_s3_bucket.backups.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_public_access_block" "backups" {
  bucket                  = aws_s3_bucket.backups.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "backups" {
  bucket = aws_s3_bucket.backups.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "backups" {
  bucket = aws_s3_bucket.backups.id

  rule {
    id     = "expire-old-backups"
    status = "Enabled"
    filter {
      prefix = "db/"
    }
    expiration {
      days = var.backup_retention_days
    }
    noncurrent_version_expiration {
      noncurrent_days = var.backup_retention_days
    }
  }
}
