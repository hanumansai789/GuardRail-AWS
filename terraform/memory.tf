resource "aws_ssm_document" "relieve_memory" {
  name            = "${var.project_name}-relieve-memory"
  document_type   = "Command"
  document_format = "JSON"
  content         = file("${path.module}/../runbooks/relieve-memory.json")
  tags            = { Project = var.project_name }
}

resource "aws_cloudwatch_metric_alarm" "memory_high" {
  alarm_name          = "${var.project_name}-memory-high"
  alarm_description   = "Memory used is 65 percent or more"
  namespace           = "GuardRail"
  metric_name         = "mem_used_percent"
  statistic           = "Average"
  period              = 60
  evaluation_periods  = 2
  threshold           = 65
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "missing"

  dimensions = {
    InstanceId = aws_instance.app.id
  }

  tags = { Project = var.project_name }
}
