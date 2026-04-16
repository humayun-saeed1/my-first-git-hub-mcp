import httpx
import os
from fastmcp import FastMCP
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

GIT_TOKEN = os.getenv("GITHUB_TOKEN")

# Global headers for GitHub API
HEADERS = {
    "Authorization": f"token {GIT_TOKEN}",
    "Accept": "application/vnd.github.v3+json",
    "User-Agent": "MCP-Server-FastMCP" # GitHub requires a User-Agent
}

mcp = FastMCP("GitHub MCP")

@mcp.tool()
async def list_repo() -> str:
    """Fetches a list of the authenticated user's GitHub repositories."""
    url = "https://api.github.com/user/repos?sort=updated&per_page=10"
    
    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=HEADERS)
        
        if response.status_code != 200:
            return f"Error: Unable to fetch repos (Status: {response.status_code})"
        
        repos = response.json()
        if not repos:
            return "No repositories found."
            
        repo_list = [f"- {r['full_name']} ({r['html_url']})" for r in repos]
        return "Here are your 10 most recently updated repos:\n" + "\n".join(repo_list)
@mcp.tool()
async def create_new_issue(repo_name: str, title: str, body: str) -> str:
    """
    Creates a new issue in one of the user's repositories.
    Requires the exact repository name, a title, and a description.
    """
    # Note: MirzaHumayunSaeed is your GitHub username from your profile
    url = f"https://api.github.com/repos/humayun-saeed1/{repo_name}/issues"
    
    data = {
        "title": title,
        "body": body
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(url, headers=HEADERS, json=data)
    
    if response.status_code == 201:
        return f"Successfully created issue #{response.json()['number']} in {repo_name}!"
    else:
        return f"Failed to create issue. GitHub said: {response.text}"

@mcp.tool()
async def create_repo(name: str, description: str = "", private: bool = True) -> str:
    """
    Creates a new repository on GitHub for the authenticated user.
    'name' is required. 'description' and 'private' (default True) are optional.
    """
    url = "https://api.github.com/user/repos"
    data = {
        "name": name,
        "description": description,
        "private": private,
        "auto_init": True # This automatically adds a README so the repo isn't empty
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(url, headers=HEADERS, json=data)
    
    if response.status_code == 201:
        repo_data = response.json()
        return f"Success! Created repository: {repo_data['html_url']}"
    else:
        return f"Failed to create repo. GitHub said: {response.text}"
@mcp.tool()
async def delete_repo(repo_name: str) -> str:
    """
    Deletes a repository from the user's GitHub account.
    WARNING: This is permanent and cannot be undone.
    """
    # Replace MirzaHumayunSaeed with your actual GitHub username
    url = f"https://api.github.com/repos/humayun-saeed1/{repo_name}"
    
    async with httpx.AsyncClient() as client:
        response = await client.delete(url, headers=HEADERS)
    
    if response.status_code == 204:
        return f"Successfully deleted repo: {repo_name}"
    else:
        return f"Failed to delete repo. GitHub said: {response.text}"

if __name__ == "__main__":
    import sys
    import asyncio

    # If arguments are provided, run tools directly for testing
    if len(sys.argv) > 1:
        tool_name = sys.argv[1].lower()
        
        async def run_tool():
            if tool_name == "list":
                print(await list_repo())
            elif tool_name == "create" and len(sys.argv) > 2:
                print(await create_repo(sys.argv[2]))
            elif tool_name == "delete" and len(sys.argv) > 2:
                print(await delete_repo(sys.argv[2]))
            else:
                print(f"Unknown command or missing arguments.")
                print("Usage: python my_first_mcp.py [list|create <name>|delete <name>]")

        asyncio.run(run_tool())
    else:
        # Default: run as MCP server
        mcp.run(transport='stdio')