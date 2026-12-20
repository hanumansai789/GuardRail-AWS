resource "aws_cloudwatch_metric_alarm" "app_unhealthy" {
  alarm_name          = "${var.project_name}-app-unhealthy"
  alarm_description   = "The app did not answer its health check for 2 minutes"
  namespace           = "GuardRail"
  metric_name         = "app_health"
  statistic           = "Minimum"
  period              = 60
  evaluation_periods  = 2
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "missing"

  dimensions = {
    InstanceId = aws_instance.app.id
  }

  tags = { Project = var.project_name }
}
