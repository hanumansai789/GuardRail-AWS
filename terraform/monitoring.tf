# Alarm: fires when the app process count drops below 1 (the app is down)
resource "aws_cloudwatch_metric_alarm" "app_process_down" {
  alarm_name          = "${var.project_name}-app-process-down"
  alarm_description   = "GuardRail: the sample app process is not running"
  namespace           = "GuardRail"
  metric_name         = "procstat_lookup_pid_count"
  statistic           = "Minimum"
  period              = 60
  evaluation_periods  = 2
  datapoints_to_alarm = 2
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"

  dimensions = {
    InstanceId = aws_instance.app.id
    pattern    = "/opt/guardrail/app.py"
    pid_finder = "native"
  }

  tags = {
    Project = var.project_name
  }
}