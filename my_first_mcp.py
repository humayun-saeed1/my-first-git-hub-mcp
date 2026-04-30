import asyncio
import os
import sys
from typing import Any

import httpx
from dotenv import load_dotenv
from fastmcp import FastMCP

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

BASE_API_URL = "https://api.github.com"


def _ensure_token() -> str | None:
    if not GIT_TOKEN:
        return "GITHUB_TOKEN is not configured. Add it to your .env file."
    return None


async def _github_request(
    method: str, endpoint: str, json_data: dict[str, Any] | None = None
) -> tuple[bool, str, dict[str, Any] | list[dict[str, Any]] | None]:
    """Send a request to GitHub API and return normalized result."""
    token_error = _ensure_token()
    if token_error:
        return False, token_error, None

    url = f"{BASE_API_URL}{endpoint}"
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.request(
                method=method,
                url=url,
                headers=HEADERS,
                json=json_data,
            )
    except httpx.RequestError as exc:
        return False, f"Network error while contacting GitHub: {exc}", None

    try:
        payload = response.json()
    except ValueError:
        payload = None

    if response.status_code >= 400:
        if isinstance(payload, dict) and payload.get("message"):
            return False, f"GitHub API error ({response.status_code}): {payload['message']}", None
        return False, f"GitHub API error ({response.status_code}): {response.text}", None

    return True, "ok", payload


async def _get_authenticated_username() -> tuple[bool, str]:
    ok, message, payload = await _github_request("GET", "/user")
    if not ok:
        return False, message
    if not isinstance(payload, dict) or not payload.get("login"):
        return False, "Unable to resolve authenticated GitHub username."
    return True, str(payload["login"])


@mcp.tool()
async def list_repo(limit: int = 10) -> str:
    """Fetches a list of the authenticated user's GitHub repositories."""
    limit = max(1, min(limit, 100))
    ok, message, payload = await _github_request(
        "GET", f"/user/repos?sort=updated&per_page={limit}"
    )
    if not ok:
        return message
    if not isinstance(payload, list) or not payload:
        return "No repositories found."

    repo_list = [f"- {r['full_name']} ({r['html_url']})" for r in payload]
    return f"Here are your {len(repo_list)} most recently updated repos:\n" + "\n".join(repo_list)


@mcp.tool()
async def get_repo_details(owner: str, repo_name: str) -> str:
    """Returns key details for a repository."""
    ok, message, payload = await _github_request("GET", f"/repos/{owner}/{repo_name}")
    if not ok:
        return message
    if not isinstance(payload, dict):
        return "Unexpected response from GitHub."

    return (
        f"Repository: {payload.get('full_name', f'{owner}/{repo_name}')}\n"
        f"Description: {payload.get('description') or 'No description'}\n"
        f"Visibility: {'private' if payload.get('private') else 'public'}\n"
        f"Default branch: {payload.get('default_branch')}\n"
        f"Open issues: {payload.get('open_issues_count')}\n"
        f"Stars: {payload.get('stargazers_count')}\n"
        f"URL: {payload.get('html_url')}"
    )


@mcp.tool()
async def create_new_issue(
    repo_name: str,
    title: str,
    body: str,
    owner: str = "",
) -> str:
    """
    Creates a new issue in one of the user's repositories.
    Requires the exact repository name, a title, and a description.
    If owner is omitted, uses the authenticated GitHub user.
    """
    repo_owner = owner.strip()
    if not repo_owner:
        owner_ok, owner_value = await _get_authenticated_username()
        if not owner_ok:
            return owner_value
        repo_owner = owner_value

    ok, message, payload = await _github_request(
        "POST",
        f"/repos/{repo_owner}/{repo_name}/issues",
        json_data={"title": title, "body": body},
    )
    if not ok:
        return message
    if not isinstance(payload, dict):
        return "Issue created, but response was not in expected format."
    return f"Successfully created issue #{payload.get('number')} in {repo_owner}/{repo_name}!"


@mcp.tool()
async def list_open_issues(owner: str, repo_name: str, limit: int = 10) -> str:
    """Lists open issues in a repository."""
    limit = max(1, min(limit, 100))
    ok, message, payload = await _github_request(
        "GET", f"/repos/{owner}/{repo_name}/issues?state=open&per_page={limit}"
    )
    if not ok:
        return message
    if not isinstance(payload, list):
        return "Unexpected response from GitHub."

    issues = [i for i in payload if "pull_request" not in i]
    if not issues:
        return f"No open issues found in {owner}/{repo_name}."

    issue_lines = [
        f"- #{issue['number']}: {issue['title']} ({issue['html_url']})"
        for issue in issues
    ]
    return f"Open issues in {owner}/{repo_name}:\n" + "\n".join(issue_lines)


@mcp.tool()
async def update_issue_state(owner: str, repo_name: str, issue_number: int, state: str) -> str:
    """Updates issue state. Valid states are 'open' or 'closed'."""
    normalized_state = state.strip().lower()
    if normalized_state not in {"open", "closed"}:
        return "Invalid state. Use 'open' or 'closed'."

    ok, message, payload = await _github_request(
        "PATCH",
        f"/repos/{owner}/{repo_name}/issues/{issue_number}",
        json_data={"state": normalized_state},
    )
    if not ok:
        return message
    if not isinstance(payload, dict):
        return "Issue updated, but response was not in expected format."
    return (
        f"Issue #{payload.get('number')} in {owner}/{repo_name} is now "
        f"{payload.get('state', normalized_state)}."
    )

@mcp.tool()
async def create_repo(name: str, description: str = "", private: bool = True) -> str:
    """
    Creates a new repository on GitHub for the authenticated user.
    'name' is required. 'description' and 'private' (default True) are optional.
    """
    ok, message, payload = await _github_request(
        "POST",
        "/user/repos",
        json_data={
            "name": name,
            "description": description,
            "private": private,
            "auto_init": True,  # Avoid creating an empty repo.
        },
    )
    if not ok:
        return message
    if not isinstance(payload, dict):
        return "Repository created, but response was not in expected format."
    return f"Success! Created repository: {payload.get('html_url')}"


@mcp.tool()
async def delete_repo(repo_name: str, owner: str = "") -> str:
    """
    Deletes a repository from the user's GitHub account.
    WARNING: This is permanent and cannot be undone.
    """
    repo_owner = owner.strip()
    if not repo_owner:
        owner_ok, owner_value = await _get_authenticated_username()
        if not owner_ok:
            return owner_value
        repo_owner = owner_value

    ok, message, _ = await _github_request("DELETE", f"/repos/{repo_owner}/{repo_name}")
    if not ok:
        return message
    return f"Successfully deleted repo: {repo_owner}/{repo_name}"

if __name__ == "__main__":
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
            elif tool_name == "issues" and len(sys.argv) > 3:
                print(await list_open_issues(sys.argv[2], sys.argv[3]))
            else:
                print(f"Unknown command or missing arguments.")
                print(
                    "Usage: python my_first_mcp.py "
                    "[list|create <name>|delete <name>|issues <owner> <repo>]"
                )

        asyncio.run(run_tool())
    else:
        # Default: run as MCP server
        mcp.run(transport='stdio')