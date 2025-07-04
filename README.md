# getFilesModifiedSince – MCP Server

A lightweight MCP server that exposes a single tool `getFilesModifiedSince`. Given a cutoff date and a repository path, it returns all files whose last Git commit is more recent than the cutoff. Includes both HTTP API and CLI interfaces.

## Features

- **Git history-based**: Uses Git commit history, not filesystem modification times
- **Recursive repository scanning**: Walks the entire repository structure
- **ISO-8601 date support**: Accepts standard UTC timestamps
- **Token counting**: Estimates token counts for files to help with LLM context limits
- **Progress tracking**: Shows progress to stderr with TTY detection
- **Zero external dependencies**: Uses only Python 3.11 standard library
- **Cross-platform**: Works on Linux and macOS
- **Docker support**: Containerized deployment ready

## Installation

### Local Installation

```bash
git clone <repository-url>
cd filesModifiedSince
```

### Docker Installation

```bash
docker build -t mcp-files-modified .
docker run -p 8080:8080 mcp-files-modified
```

## Usage

### Command Line Interface

```bash
# Basic usage
python -m mcp_tool --since 2025-07-01T00:00:00Z --repo /path/to/repo

# Disable progress output
python -m mcp_tool --since 2025-07-01T00:00:00Z --repo /path/to/repo --no-progress

# Disable token counting
python -m mcp_tool --since 2025-07-01T00:00:00Z --repo /path/to/repo --no-tokens

# Set maximum file size for token counting (default: 10MB)
python -m mcp_tool --since 2025-07-01T00:00:00Z --repo /path/to/repo --max-file-size 5242880

# Include binary files in token counting (not recommended)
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

### HTTP API

Start the server:
```bash
python -m mcp_tool.server [host] [port]
```

#### POST /getFilesModifiedSince

**Request:**
```json
{
  "since": "2025-07-01T00:00:00Z",
  "repo_path": "/path/to/repo",
  "include_tokens": true,
  "max_file_size": 10485760,
  "skip_binary": true
}
```

**Response (200 OK):**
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

**Error Response (400/500):**
```json
{
  "error": "Human-readable error message"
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

### Docker Development

```bash
# Build image
docker build -t mcp-files-modified .

# Run server
docker run -p 8080:8080 mcp-files-modified

# Run CLI (requires mounting repository)
docker run -v /path/to/repo:/repo mcp-files-modified \
  python -m mcp_tool --since 2025-07-01T00:00:00Z --repo /repo
```

## Architecture

```
mcp_tool/
├── __init__.py         # Package initialization
├── __main__.py         # Package entry point
├── git_utils.py        # Git operations (subprocess wrappers)
├── core.py             # Business logic and progress tracking
├── cli.py              # Command-line interface
├── server.py           # HTTP server (WSGI application)
└── token_utils.py      # Token counting utilities
```

## Requirements

- Python 3.11+
- Git available in PATH
- No external Python dependencies

## License

[Your License Here]

## Contributing

[Contributing Guidelines Here]