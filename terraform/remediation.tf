# GuardRail remediation: the restart recipe and the Lambda's permission to run it.

resource "aws_ssm_document" "restart_app" {
  name            = "${var.project_name}-restart-app"
  document_type   = "Command"
  document_format = "JSON"
  content         = file("${path.module}/../runbooks/restart-guardrail-app.json")

  tags = {
    Project = var.project_name
  }
}

resource "aws_iam_role_policy" "incident_lambda_run_restart" {
  name = "${var.project_name}-run-restart-document"
  role = aws_iam_role.incident_lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "RunRestartDocumentOnGuardrailServerOnly"
        Effect   = "Allow"
        Action   = "ssm:SendCommand"
        Resource = [aws_ssm_document.restart_app.arn, aws_ssm_document.clean_disk.arn, aws_ssm_document.relieve_memory.arn, aws_instance.app.arn]
      }
    ]
  })
}
resource "aws_iam_role_policy" "incident_lambda_read_result" {
  name = "${var.project_name}-read-command-result"
  role = aws_iam_role.incident_lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid      = "ReadRestartCommandResult"
      Effect   = "Allow"
      Action   = "ssm:GetCommandInvocation"
      Resource = "*"
    }]
  })
}