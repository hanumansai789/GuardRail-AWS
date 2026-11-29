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

variable "vpc_cidr" {
  description = "IP address range of the GuardRail VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidr" {
  description = "IP address range of the public subnet"
  type        = string
  default     = "10.0.1.0/24"
}

variable "availability_zone" {
  description = "Availability Zone where the subnet and EC2 will be placed"
  type        = string
  default     = "ap-south-1a"
}