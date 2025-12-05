#!/usr/bin/env python3
"""
Deploy Test Environment Script
Deploys ephemeral test workloads to GCP for validation.
This replaces the mock implementation with real GCP integration.
"""

import os
import sys
import json
import subprocess
from typing import Dict, Any, Optional
from google.cloud import run_v2
from google.cloud import compute_v1
from google.cloud import storage
from google.cloud import logging as cloud_logging
from google.auth import default

# Add parent directory to path for utils import
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))
try:
    from utils.toon_utils import from_toon, to_toon
    TOON_AVAILABLE = True
except ImportError:
    try:
        from toon import decode as from_toon, encode as to_toon
        TOON_AVAILABLE = True
    except ImportError:
        TOON_AVAILABLE = False

def deploy_cloud_run_service(
    project_id: str,
    location: str,
    service_name: str,
    image_url: str,
    service_account: Optional[str] = None,
    env_vars: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Deploy a Cloud Run service for testing.
    
    Args:
        project_id: GCP project ID
        location: GCP region
        service_name: Name for the Cloud Run service
        image_url: Container image URL
        service_account: Service account email (optional)
        env_vars: Environment variables dict
    
    Returns:
        Deployment status and endpoints
    """
    try:
        client = run_v2.ServicesClient()
        parent = f"projects/{project_id}/locations/{location}"
        
        # Create service configuration
        service = run_v2.Service()
        service.template.containers = [run_v2.Container()]
        service.template.containers[0].image = image_url
        
        if env_vars:
            service.template.containers[0].env = [
                run_v2.EnvVar(name=k, value=v) for k, v in env_vars.items()
            ]
        
        if service_account:
            service.template.service_account = service_account
        
        # Deploy service
        operation = client.create_service(
            parent=parent,
            service=service,
            service_id=service_name
        )
        
        # Wait for operation to complete
        response = operation.result(timeout=300)
        
        return {
            "status": "DEPLOYED",
            "service_name": response.name,
            "url": response.uri,
            "endpoints": {
                "cloud_run_url": response.uri,
                "api_url": response.uri
            },
            "details": f"Cloud Run service {service_name} deployed successfully"
        }
    except Exception as e:
        return {
            "status": "DEPLOY_FAILED",
            "error": str(e),
            "details": f"Failed to deploy Cloud Run service: {str(e)}"
        }

def deploy_compute_instance(
    project_id: str,
    zone: str,
    instance_name: str,
    machine_type: str,
    image_family: str = "debian-11",
    startup_script: Optional[str] = None
) -> Dict[str, Any]:
    """
    Deploy a Compute Engine instance for testing.
    
    Args:
        project_id: GCP project ID
        zone: GCP zone
        instance_name: Name for the instance
        machine_type: Machine type (e.g., "n1-standard-1")
        image_family: Image family to use
        startup_script: Startup script content
    
    Returns:
        Deployment status and instance details
    """
    try:
        instance_client = compute_v1.InstancesClient()
        image_client = compute_v1.ImagesClient()
        
        # Get the latest image
        image_response = image_client.get_from_family(
            project="debian-cloud",
            family=image_family
        )
        
        # Configure the instance
        instance = compute_v1.Instance()
        instance.name = instance_name
        instance.machine_type = f"zones/{zone}/machineTypes/{machine_type}"
        
        # Attach disk
        disk = compute_v1.AttachedDisk()
        disk.initialize_params = compute_v1.AttachedDiskInitializeParams()
        disk.initialize_params.source_image = image_response.self_link
        disk.auto_delete = True
        disk.boot = True
        instance.disks = [disk]
        
        # Add startup script if provided
        if startup_script:
            instance.metadata = compute_v1.Metadata()
            instance.metadata.items = [
                compute_v1.Items(key="startup-script", value=startup_script)
            ]
        
        # Create instance
        operation = instance_client.insert(
            project=project_id,
            zone=zone,
            instance_resource=instance
        )
        
        # Wait for operation
        wait_operation = operation.result()
        
        # Get instance details
        instance_details = instance_client.get(
            project=project_id,
            zone=zone,
            instance=instance_name
        )
        
        return {
            "status": "DEPLOYED",
            "instance_name": instance_name,
            "zone": zone,
            "internal_ip": instance_details.network_interfaces[0].network_interfaces[0].network_ip,
            "external_ip": instance_details.network_interfaces[0].access_configs[0].nat_ip if instance_details.network_interfaces[0].access_configs else None,
            "details": f"Compute Engine instance {instance_name} deployed successfully"
        }
    except Exception as e:
        return {
            "status": "DEPLOY_FAILED",
            "error": str(e),
            "details": f"Failed to deploy Compute Engine instance: {str(e)}"
        }

def deploy_test_environment_from_iac(
    project_id: str,
    iac_config: Dict[str, Any],
    config: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Deploy test environment based on IaC configuration.
    
    Args:
        project_id: GCP project ID
        iac_config: Infrastructure as Code configuration (TOON decoded)
        config: Additional configuration
    
    Returns:
        Deployment status and endpoints
    """
    test_env_type = iac_config.get("test_env_type", "cloud_run")
    
    if test_env_type == "production":
        return {
            "status": "DEPLOY_FAILED",
            "error": "Policy violation",
            "details": "Cannot deploy 'production' environment type in test. Policy violation."
        }
    
    if test_env_type == "cloud_run":
        return deploy_cloud_run_service(
            project_id=project_id,
            location=config.get("location", "us-central1"),
            service_name=iac_config.get("service_name", "test-service"),
            image_url=iac_config.get("image_url", "gcr.io/cloudrun/hello"),
            service_account=config.get("service_account"),
            env_vars=iac_config.get("environment_variables", {})
        )
    elif test_env_type == "compute_engine":
        return deploy_compute_instance(
            project_id=project_id,
            zone=config.get("zone", "us-central1-a"),
            instance_name=iac_config.get("instance_name", "test-instance"),
            machine_type=iac_config.get("machine_type", "n1-standard-1"),
            startup_script=iac_config.get("startup_script")
        )
    else:
        return {
            "status": "DEPLOY_FAILED",
            "error": "Unsupported environment type",
            "details": f"Environment type '{test_env_type}' is not supported"
        }

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: deploy_test_environment.py <project_id> <iac_config_toon> [config_toon]", file=sys.stderr)
        sys.exit(1)
    
    project_id = sys.argv[1]
    
    # Try to decode as Toon first, fallback to JSON
    try:
        if TOON_AVAILABLE:
            iac_config = from_toon(sys.argv[2])
            config = from_toon(sys.argv[3]) if len(sys.argv) > 3 else {}
        else:
            raise ValueError("Toon not available")
    except:
        # Fallback to JSON
        iac_config = json.loads(sys.argv[2])
        config = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
    
    result = deploy_test_environment_from_iac(project_id, iac_config, config)
    
    # Output in Toon format if available, otherwise JSON
    if TOON_AVAILABLE:
        print(to_toon(result))
    else:
        print(json.dumps(result, indent=2))
