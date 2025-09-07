#!/usr/bin/env python3
"""
Azure DevOps MCP Server Template
Based on the Supabase MCP Server structure
"""

import asyncio
import json
import logging
import requests
from typing import Any, Dict, List
from datetime import datetime

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Resource, Tool, TextContent
from mcp.server.models import InitializationOptions, ServerCapabilities

# Import configuration
from config import (
    AZURE_DEVOPS_ORG,
    AZURE_DEVOPS_PROJECT,
    AZURE_DEVOPS_TOKEN,
    AZURE_DEVOPS_BASE_URL,
    AZURE_DEVOPS_RESOURCES
)

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize MCP server
server = Server("azure-devops-mcp")

# Configuration is now imported from config.py


@server.list_resources()
async def handle_list_resources() -> List[Resource]:
    """List all available Azure DevOps resources"""
    logger.info("Listing Azure DevOps resources...")

    resources = []
    for resource in AZURE_DEVOPS_RESOURCES:
        resources.append(
            Resource(
                uri=f"azure-devops://{resource}",
                name=f"🔧 {resource.title()}",
                description=f"Access {resource} from Azure DevOps",
                mimeType="application/json"
            )
        )

    logger.info(f"Found {len(resources)} Azure DevOps resources")
    return resources


@server.list_tools()
async def handle_list_tools() -> List[Tool]:
    """Define all available MCP tools for Azure DevOps operations"""
    return [
        Tool(
            name="get_workitems",
            description="Get work items from Azure DevOps",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "WIQL query to filter work items"
                    },
                    "ids": {
                        "type": "array",
                        "items": {"type": "integer"},
                        "description": "Specific work item IDs to retrieve"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of work items to return",
                        "default": 50
                    }
                }
            }
        ),
        Tool(
            name="get_repositories",
            description="Get Git repositories from Azure DevOps",
            inputSchema={
                "type": "object",
                "properties": {
                    "repository_name": {
                        "type": "string",
                        "description": "Specific repository name (optional)"
                    }
                }
            }
        ),
        Tool(
            name="get_pullrequests",
            description="Get pull requests from Azure DevOps",
            inputSchema={
                "type": "object",
                "properties": {
                    "repository_id": {
                        "type": "string",
                        "description": "Repository ID to get PRs from"
                    },
                    "status": {
                        "type": "string",
                        "enum": ["active", "completed", "abandoned", "all"],
                        "description": "Pull request status filter",
                        "default": "all"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of PRs to return",
                        "default": 20
                    }
                }
            }
        ),
        Tool(
            name="get_builds",
            description="Get build pipelines and their status",
            inputSchema={
                "type": "object",
                "properties": {
                    "definition_id": {
                        "type": "integer",
                        "description": "Specific build definition ID (optional)"
                    },
                    "status": {
                        "type": "string",
                        "enum": ["inProgress", "completed", "cancelling", "postponed", "notStarted", "all"],
                        "description": "Build status filter",
                        "default": "all"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of builds to return",
                        "default": 20
                    }
                }
            }
        ),
        Tool(
            name="get_commits",
            description="Get Git commits from a repository",
            inputSchema={
                "type": "object",
                "properties": {
                    "repository_id": {
                        "type": "string",
                        "description": "Repository ID to get commits from"
                    },
                    "branch": {
                        "type": "string",
                        "description": "Branch name (default: main/master)",
                        "default": "main"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of commits to return",
                        "default": 20
                    }
                },
                "required": ["repository_id"]
            }
        ),
        Tool(
            name="create_workitem",
            description="Create a new work item in Azure DevOps",
            inputSchema={
                "type": "object",
                "properties": {
                    "work_item_type": {
                        "type": "string",
                        "enum": ["Bug", "Feature", "Task", "User Story", "Epic"],
                        "description": "Type of work item to create"
                    },
                    "title": {
                        "type": "string",
                        "description": "Title of the work item"
                    },
                    "description": {
                        "type": "string",
                        "description": "Description of the work item"
                    },
                    "assigned_to": {
                        "type": "string",
                        "description": "Email of the person to assign to"
                    },
                    "area_path": {
                        "type": "string",
                        "description": "Area path for the work item"
                    },
                    "iteration_path": {
                        "type": "string",
                        "description": "Iteration path for the work item"
                    }
                },
                "required": ["work_item_type", "title"]
            }
        )
    ]


@server.call_tool()
async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Execute the requested Azure DevOps tool with given arguments"""
    logger.info(f"Executing Azure DevOps tool: {name} with args: {arguments}")

    try:
        if name == "get_workitems":
            return await get_workitems(arguments)
        elif name == "get_repositories":
            return await get_repositories(arguments)
        elif name == "get_pullrequests":
            return await get_pullrequests(arguments)
        elif name == "get_builds":
            return await get_builds(arguments)
        elif name == "get_commits":
            return await get_commits(arguments)
        elif name == "create_workitem":
            return await create_workitem(arguments)
        else:
            return [TextContent(
                type="text",
                text=f"❌ Unknown tool: {name}"
            )]

    except Exception as e:
        logger.error(f"Error executing Azure DevOps tool {name}: {e}")
        return [TextContent(
            type="text",
            text=f"❌ Error executing {name}: {str(e)}"
        )]


async def get_workitems(args: Dict[str, Any]) -> List[TextContent]:
    """Get work items from Azure DevOps"""
    url = f"{AZURE_DEVOPS_BASE_URL}/wit/wiql"

    # Default query to get recent work items
    query = args.get(
        "query", "SELECT [System.Id], [System.Title], [System.State], [System.AssignedTo] FROM WorkItems WHERE [System.TeamProject] = @project ORDER BY [System.ChangedDate] DESC")

    headers = {
        "Authorization": f"Basic {AZURE_DEVOPS_TOKEN}",
        "Content-Type": "application/json",
        "Accept": "application/json; api-version=7.0"
    }

    payload = {
        "query": query
    }

    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()

    data = response.json()

    return [TextContent(
        type="text",
        text=json.dumps(data, indent=2, default=str)
    )]


async def get_repositories(args: Dict[str, Any]) -> List[TextContent]:
    """Get Git repositories from Azure DevOps"""
    url = f"{AZURE_DEVOPS_BASE_URL}/git/repositories"

    headers = {
        "Authorization": f"Basic {AZURE_DEVOPS_TOKEN}",
        "Accept": "application/json; api-version=7.0"
    }

    response = requests.get(url, headers=headers)
    response.raise_for_status()

    data = response.json()

    # Filter by repository name if specified
    repository_name = args.get("repository_name")
    if repository_name:
        data["value"] = [repo for repo in data["value"]
                         if repository_name.lower() in repo["name"].lower()]

    return [TextContent(
        type="text",
        text=json.dumps(data, indent=2, default=str)
    )]


async def get_pullrequests(args: Dict[str, Any]) -> List[TextContent]:
    """Get pull requests from Azure DevOps"""
    repository_id = args.get("repository_id")
    if not repository_id:
        return [TextContent(
            type="text",
            text="❌ repository_id is required for get_pullrequests"
        )]

    url = f"{AZURE_DEVOPS_BASE_URL}/git/repositories/{repository_id}/pullrequests"

    headers = {
        "Authorization": f"Basic {AZURE_DEVOPS_TOKEN}",
        "Accept": "application/json; api-version=7.0"
    }

    params = {
        "status": args.get("status", "all"),
        "$top": args.get("limit", 20)
    }

    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()

    data = response.json()

    return [TextContent(
        type="text",
        text=json.dumps(data, indent=2, default=str)
    )]


async def get_builds(args: Dict[str, Any]) -> List[TextContent]:
    """Get build pipelines from Azure DevOps"""
    url = f"{AZURE_DEVOPS_BASE_URL}/build/builds"

    headers = {
        "Authorization": f"Basic {AZURE_DEVOPS_TOKEN}",
        "Accept": "application/json; api-version=7.0"
    }

    params = {
        "$top": args.get("limit", 20)
    }

    if args.get("definition_id"):
        params["definitions"] = args["definition_id"]

    if args.get("status") != "all":
        params["statusFilter"] = args["status"]

    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()

    data = response.json()

    return [TextContent(
        type="text",
        text=json.dumps(data, indent=2, default=str)
    )]


async def get_commits(args: Dict[str, Any]) -> List[TextContent]:
    """Get Git commits from Azure DevOps"""
    repository_id = args["repository_id"]
    branch = args.get("branch", "main")
    limit = args.get("limit", 20)

    url = f"{AZURE_DEVOPS_BASE_URL}/git/repositories/{repository_id}/commits"

    headers = {
        "Authorization": f"Basic {AZURE_DEVOPS_TOKEN}",
        "Accept": "application/json; api-version=7.0"
    }

    params = {
        "branch": branch,
        "$top": limit
    }

    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()

    data = response.json()

    return [TextContent(
        type="text",
        text=json.dumps(data, indent=2, default=str)
    )]


async def create_workitem(args: Dict[str, Any]) -> List[TextContent]:
    """Create a new work item in Azure DevOps"""
    work_item_type = args["work_item_type"]
    title = args["title"]

    url = f"{AZURE_DEVOPS_BASE_URL}/wit/workitems/${work_item_type}"

    headers = {
        "Authorization": f"Basic {AZURE_DEVOPS_TOKEN}",
        "Content-Type": "application/json-patch+json"
    }

    # Build the work item data
    operations = [
        {"op": "add", "path": "/fields/System.Title", "value": title}
    ]

    if args.get("description"):
        operations.append(
            {"op": "add", "path": "/fields/System.Description", "value": args["description"]})

    if args.get("assigned_to"):
        operations.append(
            {"op": "add", "path": "/fields/System.AssignedTo", "value": args["assigned_to"]})

    if args.get("area_path"):
        operations.append(
            {"op": "add", "path": "/fields/System.AreaPath", "value": args["area_path"]})

    if args.get("iteration_path"):
        operations.append(
            {"op": "add", "path": "/fields/System.IterationPath", "value": args["iteration_path"]})

    response = requests.patch(url, headers=headers, json=operations)
    response.raise_for_status()

    data = response.json()

    return [TextContent(
        type="text",
        text=json.dumps(data, indent=2, default=str)
    )]


async def main():
    """Main function to run the Azure DevOps MCP server"""
    logger.info("Starting Azure DevOps MCP Server...")

    try:
        # Start MCP server
        async with stdio_server() as (read_stream, write_stream):
            logger.info("🚀 Azure DevOps MCP Server running...")

            await server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="azure-devops-mcp",
                    server_version="1.0.0",
                    capabilities=ServerCapabilities(
                        tools={},
                        resources={}
                    )
                )
            )

    except Exception as e:
        logger.error(f"Failed to start Azure DevOps MCP server: {e}")
        print("\n" + "="*50)
        print("🚨 Azure DevOps MCP Server Failed to Start")
        print("="*50)
        print(f"Error: {e}")
        print("\n💡 Troubleshooting:")
        print("1. Check your Azure DevOps organization and project names")
        print("2. Verify your Personal Access Token has correct permissions")
        print("3. Ensure you have access to the specified project")
        print("4. Check your internet connection")

if __name__ == "__main__":
    asyncio.run(main())
