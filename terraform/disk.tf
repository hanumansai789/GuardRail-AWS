resource "aws_ssm_document" "clean_disk" {
  name            = "${var.project_name}-clean-disk"
  document_type   = "Command"
  document_format = "JSON"
  content         = file("${path.module}/../runbooks/clean-guardrail-disk.json")
  tags            = { Project = var.project_name }
}

# treat_missing_data stays "missing" on purpose: if the dimensions below are wrong,
# the alarm shows INSUFFICIENT_DATA, so a mistake is visible instead of hidden.
resource "aws_cloudwatch_metric_alarm" "disk_high" {
  alarm_name          = "${var.project_name}-disk-high"
  alarm_description   = "Root disk is 80 percent full or more"
  namespace           = "GuardRail"
  metric_name         = "disk_used_percent"
  statistic           = "Average"
  period              = 60
  evaluation_periods  = 2
  threshold           = 80
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "missing"

  dimensions = {
    InstanceId = aws_instance.app.id
    device     = "nvme0n1p1"
    fstype     = "xfs"
    path       = "/"
  }

  tags = { Project = var.project_name }
}