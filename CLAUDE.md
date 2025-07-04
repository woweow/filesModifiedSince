# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a lightweight MCP (Model Context Protocol) server that provides a single tool `getFilesModifiedSince`. The tool analyzes Git history to find files modified after a specified cutoff date, returning results based on Git commit timestamps rather than filesystem modification times. It includes token counting capabilities to help with LLM context management.

The project provides dual entry points: a CLI for local development and testing, and a FastMCP server for deployment in production environments.

## Architecture

The codebase follows a layered architecture with clear separation of concerns:

- **`git_utils.py`**: Low-level Git operations using subprocess calls. Contains functions for repository validation, commit discovery, and file history querying.
- **`core.py`**: Business logic layer that orchestrates Git operations, handles date parsing, implements progress tracking, and manages the main workflow.
- **`cli.py`**: Command-line interface using argparse that provides JSON output to stdout and progress to stderr.
- **`mcp_server.py`**: FastMCP server that exposes the functionality as an MCP tool for deployment.
- **`token_utils.py`**: Token estimation utilities for analyzing file content and estimating token counts for LLM usage.

The data flow is: CLI/MCP → core.py → git_utils.py → subprocess Git commands.

## Installation and Usage

### Development Usage (from Git Repository)
```bash
# Clone the repository
git clone <repo-url>
cd filesModifiedSince

# Run directly from the repository (works from any directory)
python /path/to/filesModifiedSince/mcp_tool --since 2025-01-01T00:00:00Z --repo .

# Or run from within the repository directory
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo .

# Run without token counting
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo . --no-tokens

# Run with custom file size limit
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo . --max-file-size 5242880

# Test with external repository
git clone <repo-url> test-repo
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo test-repo
```

### Package Installation (Production Use)
```bash
# Install from local directory for development
pip install -e .

# Install from local directory for production
pip install .

# Install with development dependencies
pip install -e ".[dev]"

# After installation, use the console script
mcp-files-modified-since --since 2025-01-01T00:00:00Z --repo .
```

### Re-installation After Development
```bash
# Uninstall existing package
pip uninstall mcp-files-modified-since

# Reinstall from current directory
pip install -e .

# Or for production install
pip install .
```

### MCP Server Deployment
```bash
# Install as MCP server (requires fastmcp)
uv run mcp install /path/to/mcp_server.py

# For pipeline deployment, package can be installed via pip first
pip install /path/to/package
uv run mcp install mcp_server.py
```

### Usage Examples
```bash
# Basic usage - files modified since specific date
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo .

# With installed package
mcp-files-modified-since --since 2025-01-01T00:00:00Z --repo .

# Disable progress output
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo . --no-progress

# Include binary files in token counting
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo . --include-binary

# Set maximum file size for token counting (5MB)
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo . --max-file-size 5242880
```

## Critical Implementation Details

### Date Handling
- Only accepts ISO-8601 UTC format: `YYYY-MM-DDTHH:MM:SSZ`
- Uses `datetime.strptime()` with exact format matching
- All Git operations use ISO dates via `git log --format=%cI`

### Progress Tracking
- Progress goes to stderr to keep stdout clean for JSON output
- TTY detection: single-line updates (`\r`) vs. periodic output every 10 files
- Implemented in `core.py:get_files_modified_since()`

### Git Integration Strategy
- Uses Git's `rev-list --before` to find cutoff commit
- Compares against HEAD using `git diff --name-only`
- Gets individual file timestamps with `git log -1 --format=%cI -- <file>`
- Falls back to empty tree hash (`4b825dc642cb6eb9a060e54bf8d69288fbee4904`) when no commits exist before cutoff

### Error Handling Patterns
- ValueError for client errors (400 HTTP responses)
- RuntimeError for server/Git errors (500 HTTP responses)
- Git subprocess errors are captured and re-raised with context

## Constraints and Requirements

- **Core functionality**: Uses only Python 3.11 standard library
- **MCP deployment**: Requires `fastmcp` dependency for server functionality
- **Git dependency**: Requires `git` executable in PATH
- **Cross-platform**: Tested on Linux and macOS
- **Security**: Uses `subprocess.run()` with list arguments (no shell injection)
- **Dual entry points**: CLI for development, MCP server for production

## MCP Tool Contract

The MCP server exposes a single tool `getFilesModifiedSince` that accepts:
- `since`: ISO-8601 UTC date string (YYYY-MM-DDTHH:MM:SSZ)
- `repo_path`: Absolute path to Git repository
- `include_tokens`: Whether to estimate token counts (default: true)
- `max_file_size`: Maximum file size for token estimation in bytes (default: 10485760)
- `skip_binary`: Whether to skip binary files for token estimation (default: true)

Returns:
```json
{
  "files": [
    {
      "path": "relative/path", 
      "last_commit_iso": "timestamp",
      "estimated_tokens": 245,
      "token_status": "ok"
    }
  ], 
  "total": N,
  "total_tokens": 245
}
```

## Testing Strategy

Testing relies on real Git repositories rather than mocks to ensure Git integration works correctly. The implementation was validated against the Python CPython repository to handle large-scale scenarios.