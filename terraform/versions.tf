# Which Terraform version we need, and which provider (plugin) we use
terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source = "hashicorp/aws"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

# Tell Terraform which region to work in.
# No access keys are written here. We never hardcode secrets.
provider "aws" {
  region = var.aws_region
}
