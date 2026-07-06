# Praxis924 — Terraform: single-EC2 stack (matches docs/11_aws_ec2_deployment_plan.md)
# Copyright (c) 2026 Jayant Singh. All Rights Reserved.
#
# Provisions ONLY infrastructure: EC2 + Elastic IP + security group + a SEPARATE
# persistent data EBS volume. App code is shipped by the CD pipeline (deploy.yml),
# not by Terraform. TLS (certbot) is a manual post-apply step — see README.md.

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Project   = var.project
      ManagedBy = "terraform"
    }
  }
}

# --- Network: reuse the default VPC + one of its subnets (minimal footprint) ---
data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
}

# Pin a single subnet so the instance and its data volume share one AZ (EBS is AZ-local).
data "aws_subnet" "selected" {
  id = tolist(data.aws_subnets.default.ids)[0]
}

# --- Latest Ubuntu 24.04 LTS AMI from Canonical, matching the chosen arch --------
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-${var.instance_architecture}-server-*"]
  }
  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

# --- Security group: only 22 (your IP), 80, 443 open (docs/11 Phase 1) ----------
resource "aws_security_group" "web" {
  name        = "${var.project}-web"
  description = "Praxis924: SSH (restricted) + HTTP/HTTPS"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    description = "SSH (admin only)"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.allowed_ssh_cidr]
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
}

# --- Persistent DATA volume (Postgres/Redis live here via Docker data-root) -----
# This is the crown jewels. It is a SEPARATE resource from the instance so the box
# can be rebuilt/replaced without touching the DB. prevent_destroy blocks accidental
# `terraform destroy`; the boot script mkfs's it ONLY if it has no filesystem yet.
resource "aws_ebs_volume" "data" {
  availability_zone = data.aws_subnet.selected.availability_zone
  size              = var.data_volume_size
  type              = "gp3"
  encrypted         = true
  tags              = { Name = "${var.project}-data" }

  lifecycle {
    prevent_destroy = true
  }
}

# --- EC2 instance --------------------------------------------------------------
resource "aws_instance" "app" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  subnet_id              = data.aws_subnet.selected.id
  vpc_security_group_ids = [aws_security_group.web.id]
  key_name               = var.key_name

  root_block_device {
    volume_size           = var.root_volume_size
    volume_type           = "gp3"
    encrypted             = true
    delete_on_termination = true
  }

  user_data = templatefile("${path.module}/user_data.sh.tftpl", {
    repo_url     = var.repo_url
    domain       = var.domain
    swap_size_gb = var.swap_size_gb
  })

  # Root disk changes (AMI/size) trigger REPLACEMENT — the data volume above is
  # separate and survives. Uncomment to make replacement an explicit decision:
  # lifecycle { ignore_changes = [ami] }

  tags = { Name = "${var.project}-app" }
}

resource "aws_volume_attachment" "data" {
  # Nitro instances (t4g/t3) rename this to /dev/nvmeXn1 — the boot script mounts
  # by filesystem LABEL, not this name, so the rename is handled.
  device_name = "/dev/sdf"
  volume_id   = aws_ebs_volume.data.id
  instance_id = aws_instance.app.id
}

# --- Static public IP ----------------------------------------------------------
resource "aws_eip" "app" {
  instance = aws_instance.app.id
  domain   = "vpc"
  tags     = { Name = "${var.project}-eip" }

  lifecycle {
    prevent_destroy = true
  }
}
