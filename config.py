"""
Configuration file for Azure DevOps MCP Server
"""

import os
from typing import List
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Azure DevOps configuration
AZURE_DEVOPS_ORG = os.getenv("AZURE_DEVOPS_ORG")
AZURE_DEVOPS_PROJECT = os.getenv("AZURE_DEVOPS_PROJECT")
AZURE_DEVOPS_TOKEN = os.getenv("AZURE_DEVOPS_TOKEN")

# Validate environment variables
if not AZURE_DEVOPS_ORG:
    raise ValueError(
        "❌ AZURE_DEVOPS_ORG not found in environment variables. Please check your .env file.")

if not AZURE_DEVOPS_PROJECT:
    raise ValueError(
        "❌ AZURE_DEVOPS_PROJECT not found in environment variables. Please check your .env file.")

if not AZURE_DEVOPS_TOKEN:
    raise ValueError(
        "❌ AZURE_DEVOPS_TOKEN not found in environment variables. Please check your .env file.")

# Azure DevOps API base URL
AZURE_DEVOPS_BASE_URL = f"https://dev.azure.com/{AZURE_DEVOPS_ORG}/{AZURE_DEVOPS_PROJECT}/_apis"

# Available Azure DevOps resources
AZURE_DEVOPS_RESOURCES: List[str] = [
    "workitems",      # Work items (bugs, features, tasks)
    "repositories",   # Git repositories
    "builds",         # Build pipelines
    "releases",       # Release pipelines
    "pullrequests",   # Pull requests
    "commits",        # Git commits
    "branches",       # Git branches
    "teams",          # Teams
    "users",          # Users
    "iterations",     # Sprints/iterations
    "boards",         # Boards
    "queries"         # Work item queries
]


def get_azure_devops_client():
    """Get Azure DevOps client configuration"""
    return {
        "org": AZURE_DEVOPS_ORG,
        "project": AZURE_DEVOPS_PROJECT,
        "token": AZURE_DEVOPS_TOKEN,
        "base_url": AZURE_DEVOPS_BASE_URL
    }


def validate_azure_devops_connection():
    """Test Azure DevOps connection"""
    try:
        import requests

        url = f"{AZURE_DEVOPS_BASE_URL}/projects"
        headers = {
            "Authorization": f"Basic {AZURE_DEVOPS_TOKEN}",
            "Content-Type": "application/json"
        }

        response = requests.get(url, headers=headers)
        response.raise_for_status()

        return True
    except Exception as e:
        raise Exception(f"Failed to connect to Azure DevOps: {str(e)}")


def get_resource_list() -> List[str]:
    """Get list of available Azure DevOps resources"""
    return AZURE_DEVOPS_RESOURCES.copy()
