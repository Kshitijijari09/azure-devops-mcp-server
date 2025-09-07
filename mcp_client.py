#!/usr/bin/env python3
"""
Simple MCP client to interact with the Azure DevOps MCP server
"""

import asyncio
import json
import sys
from typing import Dict, Any


class MCPClient:
    def __init__(self, server_command: str, server_args: list, env_vars: Dict[str, str]):
        self.server_command = server_command
        self.server_args = server_args
        self.env_vars = env_vars

    async def send_request(self, method: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Send a request to the MCP server"""
        request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": method,
            "params": params or {}
        }

        # Start the MCP server process
        process = await asyncio.create_subprocess_exec(
            self.server_command,
            *self.server_args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env={**self.env_vars}
        )

        try:
            # Send the request
            request_json = json.dumps(request) + "\n"
            process.stdin.write(request_json.encode())
            await process.stdin.drain()

            # Read the response
            response_line = await process.stdout.readline()
            if response_line:
                response = json.loads(response_line.decode().strip())
                return response
            else:
                return {"error": "No response from server"}

        except Exception as e:
            return {"error": f"Error communicating with server: {e}"}
        finally:
            process.terminate()
            await process.wait()


async def interactive_mcp_session():
    """Interactive session to test MCP server tools"""

    client = MCPClient(
        server_command="python",
        server_args=["/path/to/your/azure-devops-mcp-server/main.py"],
        env_vars={
            "AZURE_DEVOPS_ORG": "your-organization",
            "AZURE_DEVOPS_PROJECT": "your-project",
            "AZURE_DEVOPS_TOKEN": "your-personal-access-token"
        }
    )

    print("🚀 Azure DevOps MCP Server Interactive Session")
    print("=" * 50)

    while True:
        print("\nAvailable commands:")
        print("1. List available tools")
        print("2. Get work items (with custom query)")
        print("3. Get repositories")
        print("4. Get builds")
        print("5. Get pull requests")
        print("6. Get commits")
        print("7. Create work item")
        print("8. Exit")

        choice = input("\nEnter your choice (1-8): ").strip()

        if choice == "1":
            response = await client.send_request("tools/list")
            print("\n📋 Available tools:")
            if "result" in response:
                tools = response["result"].get("tools", [])
                for tool in tools:
                    print(f"  - {tool['name']}: {tool['description']}")
            else:
                print(f"Error: {response}")

        elif choice == "2":
            print(
                "\nEnter your WIQL query (or press Enter for default recent work items):")
            query = input().strip()
            if not query:
                query = "SELECT [System.Id], [System.Title], [System.State], [System.AssignedTo] FROM WorkItems WHERE [System.TeamProject] = @project ORDER BY [System.ChangedDate] DESC"

            limit = input("Enter limit (default 20): ").strip()
            limit = int(limit) if limit.isdigit() else 20

            response = await client.send_request("tools/call", {
                "name": "get_workitems",
                "arguments": {"query": query, "limit": limit}
            })
            print("\n📋 Work items:")
            if "result" in response:
                result = response["result"]
                if "content" in result:
                    for item in result["content"]:
                        if item.get("type") == "text":
                            try:
                                data = json.loads(item["text"])
                                print(json.dumps(data, indent=2, default=str))
                            except json.JSONDecodeError:
                                print(item["text"])
            else:
                print(f"Error: {response}")

        elif choice == "3":
            repo_name = input("Enter repository name (optional): ").strip()
            args = {}
            if repo_name:
                args["repository_name"] = repo_name

            response = await client.send_request("tools/call", {
                "name": "get_repositories",
                "arguments": args
            })
            print("\n📁 Repositories:")
            if "result" in response:
                result = response["result"]
                if "content" in result:
                    for item in result["content"]:
                        if item.get("type") == "text":
                            try:
                                data = json.loads(item["text"])
                                print(json.dumps(data, indent=2, default=str))
                            except json.JSONDecodeError:
                                print(item["text"])
            else:
                print(f"Error: {response}")

        elif choice == "4":
            definition_id = input(
                "Enter build definition ID (optional): ").strip()
            status = input(
                "Enter status filter (inProgress, completed, all - default: all): ").strip() or "all"
            limit = input("Enter limit (default 20): ").strip()
            limit = int(limit) if limit.isdigit() else 20

            args = {"status": status, "limit": limit}
            if definition_id.isdigit():
                args["definition_id"] = int(definition_id)

            response = await client.send_request("tools/call", {
                "name": "get_builds",
                "arguments": args
            })
            print("\n🔨 Builds:")
            if "result" in response:
                result = response["result"]
                if "content" in result:
                    for item in result["content"]:
                        if item.get("type") == "text":
                            try:
                                data = json.loads(item["text"])
                                print(json.dumps(data, indent=2, default=str))
                            except json.JSONDecodeError:
                                print(item["text"])
            else:
                print(f"Error: {response}")

        elif choice == "5":
            repo_id = input("Enter repository ID: ").strip()
            if not repo_id:
                print("Repository ID is required for pull requests")
                continue

            status = input(
                "Enter status (active, completed, abandoned, all - default: all): ").strip() or "all"
            limit = input("Enter limit (default 20): ").strip()
            limit = int(limit) if limit.isdigit() else 20

            response = await client.send_request("tools/call", {
                "name": "get_pullrequests",
                "arguments": {
                    "repository_id": repo_id,
                    "status": status,
                    "limit": limit
                }
            })
            print("\n🔄 Pull requests:")
            if "result" in response:
                result = response["result"]
                if "content" in result:
                    for item in result["content"]:
                        if item.get("type") == "text":
                            try:
                                data = json.loads(item["text"])
                                print(json.dumps(data, indent=2, default=str))
                            except json.JSONDecodeError:
                                print(item["text"])
            else:
                print(f"Error: {response}")

        elif choice == "6":
            repo_id = input("Enter repository ID: ").strip()
            if not repo_id:
                print("Repository ID is required for commits")
                continue

            branch = input(
                "Enter branch name (default: main): ").strip() or "main"
            limit = input("Enter limit (default 20): ").strip()
            limit = int(limit) if limit.isdigit() else 20

            response = await client.send_request("tools/call", {
                "name": "get_commits",
                "arguments": {
                    "repository_id": repo_id,
                    "branch": branch,
                    "limit": limit
                }
            })
            print("\n📝 Commits:")
            if "result" in response:
                result = response["result"]
                if "content" in result:
                    for item in result["content"]:
                        if item.get("type") == "text":
                            try:
                                data = json.loads(item["text"])
                                print(json.dumps(data, indent=2, default=str))
                            except json.JSONDecodeError:
                                print(item["text"])
            else:
                print(f"Error: {response}")

        elif choice == "7":
            print("\nCreate new work item:")
            work_item_type = input(
                "Work item type (Bug, Feature, Task, User Story, Epic): ").strip()
            title = input("Title: ").strip()
            description = input("Description (optional): ").strip()
            assigned_to = input("Assigned to email (optional): ").strip()
            area_path = input("Area path (optional): ").strip()
            iteration_path = input("Iteration path (optional): ").strip()

            if not work_item_type or not title:
                print("Work item type and title are required")
                continue

            args = {"work_item_type": work_item_type, "title": title}
            if description:
                args["description"] = description
            if assigned_to:
                args["assigned_to"] = assigned_to
            if area_path:
                args["area_path"] = area_path
            if iteration_path:
                args["iteration_path"] = iteration_path

            response = await client.send_request("tools/call", {
                "name": "create_workitem",
                "arguments": args
            })
            print("\n✅ Work item creation result:")
            if "result" in response:
                result = response["result"]
                if "content" in result:
                    for item in result["content"]:
                        if item.get("type") == "text":
                            try:
                                data = json.loads(item["text"])
                                print(json.dumps(data, indent=2, default=str))
                            except json.JSONDecodeError:
                                print(item["text"])
            else:
                print(f"Error: {response}")

        elif choice == "8":
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid choice. Please try again.")

if __name__ == "__main__":
    asyncio.run(interactive_mcp_session())

