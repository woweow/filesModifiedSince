#!/usr/bin/env python3
"""
Main entry point for the mcp_tool package.
"""

try:
    # Try absolute import first (works when installed as package)
    from mcp_tool.cli import main
except ImportError:
    # Fall back to relative import (works when running as script)
    from .cli import main

if __name__ == "__main__":
    main()