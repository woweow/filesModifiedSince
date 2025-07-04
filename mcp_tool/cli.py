#!/usr/bin/env python3
"""
Command-line interface for getFilesModifiedSince tool.
"""

import argparse
import json
import sys
import os

from .core import get_files_modified_since


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Get files modified since a given date from Git history",
        prog="python -m mcp_tool.cli"
    )
    
    parser.add_argument(
        "--since",
        required=True,
        help="Cutoff date in ISO-8601 UTC format (YYYY-MM-DDTHH:MM:SSZ)"
    )
    
    parser.add_argument(
        "--repo",
        required=True,
        help="Path to the Git repository"
    )
    
    parser.add_argument(
        "--no-progress",
        action="store_true",
        help="Disable progress output"
    )
    
    args = parser.parse_args()
    
    try:
        # Get files modified since the specified date
        result = get_files_modified_since(
            since=args.since,
            repo_path=args.repo,
            progress_callback=None if not args.no_progress else lambda *_: None
        )
        
        # Output JSON to stdout
        print(json.dumps(result, indent=2))
        
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nOperation cancelled by user", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()