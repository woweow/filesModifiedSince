#!/usr/bin/env python3
"""
FastMCP server for the getFilesModifiedSince tool.
"""

from mcp.server.fastmcp import FastMCP
from typing import Optional
from mcp_tool.core import get_files_modified_since

# Create an MCP server
mcp = FastMCP("files-modified-since")

@mcp.tool()
def getFilesModifiedSince(
    since: str,
    repo_path: str,
    include_tokens: bool = True,
    max_file_size: int = 10485760,  # 10MB default
    skip_binary: bool = True
) -> dict:
    """
    Get all files modified since the given date from Git history.
    
    Args:
        since: ISO-8601 UTC date string (YYYY-MM-DDTHH:MM:SSZ)
        repo_path: Path to the Git repository
        include_tokens: Whether to estimate token counts for files
        max_file_size: Maximum file size for token estimation (bytes)
        skip_binary: Whether to skip binary files for token estimation
        
    Returns:
        Dictionary with 'files' (list of file info), 'total' (count), and 'total_tokens'
    """
    # Delegate to core functionality - this keeps the MCP server lightweight
    return get_files_modified_since(
        since=since,
        repo_path=repo_path,
        progress_callback=lambda *_: None,  # Disable progress output for MCP
        include_tokens=include_tokens,
        max_file_size=max_file_size,
        skip_binary=skip_binary
    )

# For direct execution, run with STDIO transport
if __name__ == "__main__":
    mcp.run(transport="stdio")
