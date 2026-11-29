# Security group for the GuardRail EC2 server (the "guard at the door").
# No inbound rules: we manage the server through Systems Manager Session Manager,
# so port 22 (SSH) is never opened to the internet.
resource "aws_security_group" "app" {
  name        = "${var.project_name}-app-sg"
  description = "GuardRail EC2 - no inbound access, HTTPS outbound only"
  vpc_id      = aws_vpc.main.id

  tags = {
    Name    = "${var.project_name}-app-sg"
    Project = var.project_name
  }
}

# Outbound rule: allow HTTPS (443) so the server can reach AWS services
resource "aws_vpc_security_group_egress_rule" "https_out" {
  security_group_id = aws_security_group.app.id
  description       = "HTTPS to AWS services (SSM, CloudWatch) and package repositories"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = "0.0.0.0/0"
}