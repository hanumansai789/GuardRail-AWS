variable "aws_region" {
  description = "AWS region where GuardRail will be deployed"
  type        = string
  default     = "ap-south-1" # Asia Pacific (Mumbai)
}

variable "project_name" {
  description = "Name prefix used for all GuardRail resources"
  type        = string
  default     = "guardrail"
}