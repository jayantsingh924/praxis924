# Praxis924 — Terraform: outputs
# Copyright (c) 2026 Jayant Singh. All Rights Reserved.

output "public_ip" {
  description = "Elastic IP — point the domain's A record here and use it as DEPLOY_HOST."
  value       = aws_eip.app.public_ip
}

output "instance_id" {
  description = "EC2 instance ID."
  value       = aws_instance.app.id
}

output "data_volume_id" {
  description = "Persistent data EBS volume ID (holds Postgres/Redis — protected by prevent_destroy)."
  value       = aws_ebs_volume.data.id
}

output "ssh_command" {
  description = "Convenience SSH command (assumes the 'ubuntu' user)."
  value       = "ssh ubuntu@${aws_eip.app.public_ip}"
}
