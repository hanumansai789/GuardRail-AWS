resource "aws_sqs_queue" "incident_dlq" {
  name                      = "${var.project_name}-incident-dlq"
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true

  tags = { Project = var.project_name }
}

resource "aws_iam_role_policy" "incident_lambda_dlq" {
  name = "${var.project_name}-send-to-dlq"
  role = aws_iam_role.incident_lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid      = "SendFailedEventsToDlq"
      Effect   = "Allow"
      Action   = ["sqs:SendMessage"]
      Resource = aws_sqs_queue.incident_dlq.arn
    }]
  })
}
