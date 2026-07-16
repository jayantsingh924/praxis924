# Praxis924 — outputs.
# Copyright (c) 2026 Jayant Singh. All Rights Reserved.

output "public_ip" {
  description = "Elastic IP — point the domain's A record here."
  value       = aws_eip.app.public_ip
}

output "instance_id" {
  description = "EC2 instance id."
  value       = aws_instance.app.id
}

output "data_volume_id" {
  description = "Data EBS volume id (the DB lives here — treat as load-bearing). null when create_data_volume = false."
  value       = one(aws_ebs_volume.data[*].id)
}

output "backups_bucket" {
  description = "S3 bucket for off-box DB backups. Set BACKUP_S3_BUCKET in .env to this."
  value       = aws_s3_bucket.backups.bucket
}

output "ssh_hint" {
  description = "Convenience SSH command."
  value       = "ssh -i <your-key.pem> ubuntu@${aws_eip.app.public_ip}"
}
