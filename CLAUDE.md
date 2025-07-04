# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a lightweight MCP (Model Context Protocol) server that provides a single tool `getFilesModifiedSince`. The tool analyzes Git history to find files modified after a specified cutoff date, returning results based on Git commit timestamps rather than filesystem modification times. It includes token counting capabilities to help with LLM context management.

## Architecture

The codebase follows a layered architecture with clear separation of concerns:

- **`git_utils.py`**: Low-level Git operations using subprocess calls. Contains functions for repository validation, commit discovery, and file history querying.
- **`core.py`**: Business logic layer that orchestrates Git operations, handles date parsing, implements progress tracking, and manages the main workflow.
- **`cli.py`**: Command-line interface using argparse that provides JSON output to stdout and progress to stderr.
- **`server.py`**: HTTP server using WSGI that exposes the functionality as a REST API with proper error handling.
- **`token_utils.py`**: Token estimation utilities for analyzing file content and estimating token counts for LLM usage.

The data flow is: CLI/HTTP → core.py → git_utils.py → subprocess Git commands.

## Key Commands

### Testing and Development
```bash
# Run CLI with current repository
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo .

# Run CLI without token counting
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo . --no-tokens

# Run CLI with custom file size limit
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo . --max-file-size 5242880

# Start HTTP server for testing
python -m mcp_tool.server 127.0.0.1 8080

# Test with external repository
git clone <repo-url> test-repo
python -m mcp_tool --since 2025-01-01T00:00:00Z --repo test-repo
```

### Docker Operations
```bash
# Build container
docker build -t mcp-files-modified .

# Run server in container
docker run -p 8080:8080 mcp-files-modified

# Run CLI in container (requires volume mount)
docker run -v /path/to/repo:/repo mcp-files-modified python -m mcp_tool --since 2025-01-01T00:00:00Z --repo /repo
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

- **Zero external dependencies**: Uses only Python 3.11 standard library
- **Git dependency**: Requires `git` executable in PATH
- **Cross-platform**: Tested on Linux and macOS
- **Security**: Uses `subprocess.run()` with list arguments (no shell injection)

## HTTP API Contract

The server exposes a single endpoint `POST /getFilesModifiedSince` that expects:
```json
{
  "since": "YYYY-MM-DDTHH:MM:SSZ", 
  "repo_path": "/absolute/path",
  "include_tokens": true,
  "max_file_size": 10485760,
  "skip_binary": true
}
```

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