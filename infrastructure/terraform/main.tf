terraform {
  required_version = ">= 1.6"
  required_providers {
    kubernetes = {
      source = "hashicorp/kubernetes"
      version = "~> 2.35"
    }
  }
}
variable "kubeconfig_path" {
  type = string
}
provider "kubernetes" {
  config_path = var.kubeconfig_path
}
resource "kubernetes_namespace_v1" "research" {
  metadata {
    name = "neuralcity"
  }
}
# Namespace provisioning example only; use kubernetes.yaml for workload resources.
