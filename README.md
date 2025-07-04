# getFilesModifiedSince – MCP Server

A lightweight MCP server that exposes a single tool `getFilesModifiedSince`. Given a cutoff date and a repository path, it returns all files whose last Git commit is more recent than the cutoff. Includes both FastMCP server and CLI interfaces.

## Features

- **Git history-based**: Uses Git commit history, not filesystem modification times
- **Recursive repository scanning**: Walks the entire repository structure
- **ISO-8601 date support**: Accepts standard UTC timestamps
- **Token counting**: Estimates token counts for files to help with LLM context limits
- **Progress tracking**: Shows progress to stderr with TTY detection
- **Minimal dependencies**: Core uses only Python 3.11 standard library
- **Cross-platform**: Works on Linux and macOS
- **Dual entry points**: CLI for development, MCP server for deployment
- **Pipeline ready**: Easy deployment in CI/CD environments

## Installation

### Local Development

```bash
git clone <repository-url>
cd filesModifiedSince
# CLI works immediately - no additional dependencies needed
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo .
```

**Note:** The CLI must be run from the project directory or use the full path to the mcp_tool module.

### MCP Server Deployment

The MCP server is designed to be spawned on-demand by MCP clients like Claude Code.

```bash
# Install dependencies
pip install -r requirements.txt
# Or install as package
pip install .
```

#### Claude Code Configuration

To use this MCP server with Claude Code, configure it in your `.mcp.json` file:

```json
{
  "mcpServers": {
    "files-modified-since": {
      "type": "stdio",
      "command": "python3",
      "args": ["/absolute/path/to/mcp_server.py"],
      "env": {}
    }
  }
}
```

Or use the Claude Code CLI:

```bash
# Add the MCP server to Claude Code
claude mcp add files-modified-since -- python3 /absolute/path/to/mcp_server.py
```

#### Verify Configuration

Check that the server is connected in Claude Code:

```bash
# In Claude Code, run:
/mcp
```

This should show "files-modified-since: connected".

### Pipeline Integration

For CI/CD pipelines, add to your base Linux image:

```dockerfile
# Add these 2 lines to your base Linux image Dockerfile
RUN pip install fastmcp
RUN pip install git+https://github.com/your-org/this-repo.git
```

**Alternative: Runtime Installation**
```bash
# Add these to your pipeline startup script
pip install fastmcp
pip install git+https://github.com/your-org/this-repo.git
uv run mcp install mcp_server.py
```

**Trade-offs:**
- **Base Image**: Slower builds, faster pipeline runs (recommended)
- **Runtime**: Faster builds, slower pipeline startup

## Usage

### Command Line Interface

```bash
# From the project directory
cd /path/to/filesModifiedSince
python -m mcp_tool --since 2025-07-01T00:00:00Z --repo /path/to/repo

# From any directory (using full path)
python /path/to/filesModifiedSince/mcp_tool --since 2025-07-01T00:00:00Z --repo /path/to/repo

# If installed as package
python -m mcp_tool --since 2025-07-01T00:00:00Z --repo /path/to/repo

# Options
python -m mcp_tool --since 2025-07-01T00:00:00Z --repo /path/to/repo --no-progress
python -m mcp_tool --since 2025-07-01T00:00:00Z --repo /path/to/repo --no-tokens
python -m mcp_tool --since 2025-07-01T00:00:00Z --repo /path/to/repo --max-file-size 5242880
python -m mcp_tool --since 2025-07-01T00:00:00Z --repo /path/to/repo --include-binary
```

**Example Output:**
```json
{
  "files": [
    {
      "path": "src/main.py",
      "last_commit_iso": "2025-07-03T14:30:22Z",
      "estimated_tokens": 245,
      "token_status": "ok"
    },
    {
      "path": "README.md",
      "last_commit_iso": "2025-07-02T09:15:10Z",
      "estimated_tokens": 156,
      "token_status": "ok"
    }
  ],
  "total": 2,
  "total_tokens": 401
}
```

### MCP Server

Deploy as MCP server:
```bash
uv run mcp install /path/to/mcp_server.py
```

#### Tool: getFilesModifiedSince

**Parameters:**
- `since`: "2025-07-01T00:00:00Z" (required)
- `repo_path`: "/path/to/repo" (required)
- `include_tokens`: true (optional, default: true)
- `max_file_size`: 10485760 (optional, default: 10MB)
- `skip_binary`: true (optional, default: true)

**Returns:**
```json
{
  "files": [
    {
      "path": "src/main.py",
      "last_commit_iso": "2025-07-03T14:30:22Z",
      "estimated_tokens": 245,
      "token_status": "ok"
    }
  ],
  "total": 1,
  "total_tokens": 245
}
```

## API Reference

### Parameters

- **`since`** (required): ISO-8601 UTC timestamp in format `YYYY-MM-DDTHH:MM:SSZ`
- **`repo_path`** (required): Absolute path to the Git repository
- **`include_tokens`** (optional): Enable token counting (default: true)
- **`max_file_size`** (optional): Maximum file size for token counting in bytes (default: 10MB)
- **`skip_binary`** (optional): Skip binary files for token counting (default: true)

### Response Format

- **`files`**: Array of file objects containing `path`, `last_commit_iso`, and optionally `estimated_tokens`/`token_status`
- **`total`**: Number of files found
- **`total_tokens`**: Total estimated tokens across all files (when token counting is enabled)

### Token Status Values

- **`ok`**: File processed successfully for token counting
- **`binary`**: File skipped because it's binary
- **`too_large`**: File skipped because it exceeds max_file_size
- **`read_error`**: File couldn't be read
- **`file_not_found`**: File exists in Git but not in working tree

### Error Conditions

| Condition | HTTP Code | Message |
|-----------|-----------|---------|
| Missing/invalid repo path | 400 | `repo_path must contain a .git directory` |
| Invalid date format | 400 | `since must be ISO-8601 UTC format` |
| Git not available | 500 | `git not available in PATH` |
| Git command error | 500 | Git stderr output |

## Progress Output

- **TTY mode**: Single line updates (`\rChecked 42/75 files`)
- **Non-TTY mode**: Prints every 10 files processed
- **Output target**: stderr (keeps stdout clean for JSON)

## Development

### Running Tests

```bash
# Test individual components
python test_git_utils.py
python test_core.py
python test_server_simple.py

# Test with a real repository
git clone https://github.com/osrsGoalsTracker/monorepo.git /tmp/test-repo
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo /tmp/test-repo
```

### Package Development

```bash
# Install in development mode
pip install -e .

# Install with dev dependencies
pip install -e ".[dev]"

# Test both entry points
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo .
python -c "import mcp_server; print('MCP server works')"
```

## Architecture

```
mcp_tool/
├── __init__.py         # Package initialization
├── __main__.py         # Package entry point
├── git_utils.py        # Git operations (subprocess wrappers)
├── core.py             # Business logic and progress tracking
├── cli.py              # Command-line interface
└── token_utils.py      # Token counting utilities
mcp_server.py           # FastMCP server (deployment entry point)
pyproject.toml          # Package configuration
```

## Requirements

- Python 3.11+
- Git available in PATH
- **CLI**: No external dependencies
- **MCP Server**: Requires `fastmcp` package

## License

[Your License Here]

## Contributing

[Contributing Guidelines Here]