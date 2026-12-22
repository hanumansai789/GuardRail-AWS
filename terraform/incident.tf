# GuardRail incident handler: Lambda, its role, logs, and the EventBridge trigger.

data "archive_file" "incident_handler" {
  type        = "zip"
  source_file = "${path.module}/../lambda/incident_handler.py"
  output_path = "${path.module}/incident_handler.zip"
}

resource "aws_iam_role" "incident_lambda" {
  name = "${var.project_name}-incident-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })

  tags = { Project = var.project_name }
}

resource "aws_iam_role_policy_attachment" "incident_lambda_logs" {
  role       = aws_iam_role.incident_lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_cloudwatch_log_group" "incident_lambda" {
  name              = "/aws/lambda/${var.project_name}-incident-handler"
  retention_in_days = 7

  tags = { Project = var.project_name }
}

resource "aws_lambda_function" "incident_handler" {
  function_name    = "${var.project_name}-incident-handler"
  role             = aws_iam_role.incident_lambda.arn
  runtime          = "python3.12"
  handler          = "incident_handler.lambda_handler"
  filename         = data.archive_file.incident_handler.output_path
  source_code_hash = data.archive_file.incident_handler.output_base64sha256
  timeout          = 30
  memory_size      = 128

  dead_letter_config {
    target_arn = aws_sqs_queue.incident_dlq.arn
  }

  environment {
    variables = {
      EXPECTED_ALARM  = aws_cloudwatch_metric_alarm.app_process_down.alarm_name
      RUNBOOK_NAME    = aws_ssm_document.restart_app.name
      INCIDENT_TABLE  = aws_dynamodb_table.incidents.name
      ALERT_TOPIC_ARN = aws_sns_topic.alerts.arn
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.incident_lambda,
    aws_iam_role_policy_attachment.incident_lambda_logs,
    aws_iam_role_policy.incident_lambda_dlq,
  ]

  tags = { Project = var.project_name }
}

resource "aws_cloudwatch_event_rule" "alarm_to_lambda" {
  name          = "${var.project_name}-alarm-to-incident-handler"
  description   = "Send GuardRail app-process alarm events to the incident handler"
  event_pattern = file("${path.module}/../monitoring/eventbridge-alarm-pattern.json")

  tags = { Project = var.project_name }
}

resource "aws_cloudwatch_event_target" "incident_lambda" {
  rule      = aws_cloudwatch_event_rule.alarm_to_lambda.name
  target_id = "incident-handler"
  arn       = aws_lambda_function.incident_handler.arn
}

resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.incident_handler.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.alarm_to_lambda.arn
}