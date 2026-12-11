# Look up the latest Amazon Linux 2023 image from AWS's public parameter.
# This avoids copying an AMI ID that goes out of date.
data "aws_ssm_parameter" "al2023_ami" {
  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"
}

# The GuardRail application server (the "house")
resource "aws_instance" "app" {
  ami                    = data.aws_ssm_parameter.al2023_ami.insecure_value
  instance_type          = var.instance_type
  subnet_id              = aws_subnet.public.id
  vpc_security_group_ids = [aws_security_group.app.id]
  iam_instance_profile   = aws_iam_instance_profile.ec2.name

  # Require IMDSv2 (more secure way to read instance metadata)
  metadata_options {
    http_tokens = "required"
  }

  # Encrypted 8 GB disk
  root_block_device {
    volume_size = var.root_volume_size_gb
    volume_type = "gp3"
    encrypted   = true
  }

  tags = {
    Name    = "${var.project_name}-app"
    Project = var.project_name
  }
  lifecycle {
    ignore_changes = [ami]
  }
}