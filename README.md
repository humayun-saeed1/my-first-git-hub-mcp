# GitHub MCP Server

A custom **Model Context Protocol (MCP)** server built with Python and [FastMCP](https://github.com/jlowin/fastmcp). This server allows AI agents (like Antigravity) to interact with your GitHub account to manage repositories and issues through a standardized interface.

## Features

- **Automated Repo Management**: Create, list, and delete repositories.
- **Issue Tracking**: Create, list, and update issue state.
- **Repository Insights**: Fetch key repository details.
- **Dual-Mode Execution**:
  - **Server Mode**: Runs as a standard MCP server via stdio.
  - **CLI Mode**: Allows manual testing of tools from the command line.

## Setup

### 1. Prerequisites
- Python 3.10+
- A GitHub Personal Access Token (PAT) with `repo` and `delete_repo` scopes.

### 2. Installation
Clone the repository and install dependencies in a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install httpx fastmcp python-dotenv
```

### 3. Environment Variables
Create a `.env` file in the root directory:
```env
GITHUB_TOKEN=your_github_token_here
```

## Usage

### Direct CLI Testing
You can run the tools directly using the CLI mode:
```powershell
python my_first_mcp.py list
python my_first_mcp.py create "my-new-repo"
python my_first_mcp.py issues "owner-name" "repo-name"
```

### MCP Tools

The server exposes these tools:

- `list_repo(limit=10)`
- `get_repo_details(owner, repo_name)`
- `create_repo(name, description="", private=True)`
- `delete_repo(repo_name, owner="")`
- `create_new_issue(repo_name, title, body, owner="")`
- `list_open_issues(owner, repo_name, limit=10)`
- `update_issue_state(owner, repo_name, issue_number, state)`

### IDE Integration
To use this with an AI assistant, add it to your `mcp_config.json`:
```json
{
  "mcpServers": {
    "my-github-mcp": {
      "command": "path/to/venv/python.exe",
      "args": ["path/to/my_first_mcp.py"]
    }
  }
}
```

## License
MIT
