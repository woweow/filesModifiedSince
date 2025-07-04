"""
Core business logic for retrieving files modified since a given date.
"""

import datetime
import sys
import os
from typing import Dict, List, Any, Optional

from .git_utils import (
    validate_repo,
    get_base_commit,
    list_changed_files,
    last_commit_time,
    check_git_available
)


def parse_iso_date(date_str: str) -> datetime.datetime:
    """
    Parse ISO-8601 UTC date string.
    
    Args:
        date_str: Date string in format YYYY-MM-DDTHH:MM:SSZ
        
    Returns:
        datetime object
        
    Raises:
        ValueError: If date format is invalid
    """
    try:
        return datetime.datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise ValueError("since must be ISO-8601 UTC format (YYYY-MM-DDTHH:MM:SSZ)")


def log_progress(message: str, use_stderr: bool = True) -> None:
    """
    Log progress message to stderr (or stdout if specified).
    
    Args:
        message: Message to log
        use_stderr: Whether to use stderr (default) or stdout
    """
    output = sys.stderr if use_stderr else sys.stdout
    output.write(message)
    output.flush()


def get_files_modified_since(
    since: str,
    repo_path: str,
    progress_callback: Optional[callable] = None
) -> Dict[str, Any]:
    """
    Get all files modified since the given date from Git history.
    
    Args:
        since: ISO-8601 UTC date string
        repo_path: Path to the Git repository
        progress_callback: Optional callback function for progress updates
        
    Returns:
        Dictionary with 'files' (list of file info) and 'total' (count)
        
    Raises:
        ValueError: For invalid inputs
        RuntimeError: For Git operation failures
    """
    # Validate git availability
    if not check_git_available():
        raise RuntimeError("git not available in PATH")
    
    # Validate and parse date
    try:
        cutoff_date = parse_iso_date(since)
    except ValueError as e:
        raise ValueError(str(e))
    
    # Validate repository
    if not os.path.exists(repo_path):
        raise ValueError(f"Repository path does not exist: {repo_path}")
    
    if not validate_repo(repo_path):
        raise ValueError("repo_path must contain a .git directory")
    
    # Get base commit for the cutoff date
    try:
        base_commit = get_base_commit(repo_path, since)
    except RuntimeError as e:
        raise RuntimeError(f"Failed to get base commit: {e}")
    
    # Get list of changed files
    try:
        changed_files = list_changed_files(repo_path, base_commit)
    except RuntimeError as e:
        raise RuntimeError(f"Failed to get changed files: {e}")
    
    total_files = len(changed_files)
    result_files = []
    
    # Process each file to get its last commit time
    for i, file_path in enumerate(changed_files):
        try:
            last_commit_iso = last_commit_time(repo_path, file_path)
            if last_commit_iso:
                # Parse the commit time to ensure it's after our cutoff
                commit_time = datetime.datetime.fromisoformat(
                    last_commit_iso.replace('Z', '+00:00')
                )
                
                # Only include files modified after the cutoff date
                if commit_time.replace(tzinfo=None) > cutoff_date:
                    result_files.append({
                        "path": file_path,
                        "last_commit_iso": last_commit_iso
                    })
        except RuntimeError as e:
            # Log error but continue processing other files
            log_progress(f"Warning: Failed to get commit time for {file_path}: {e}\n")
            continue
        
        # Progress reporting
        if progress_callback:
            progress_callback(i + 1, total_files)
        else:
            # Default progress reporting
            current_count = i + 1
            if sys.stdout.isatty():
                # TTY mode: update single line
                log_progress(f"\rChecked {current_count}/{total_files} files")
            else:
                # Non-TTY mode: print every 10 files
                if current_count % 10 == 0 or current_count == total_files:
                    log_progress(f"Checked {current_count}/{total_files} files\n")
    
    # Clear progress line in TTY mode
    if sys.stdout.isatty():
        log_progress(f"\rChecked {total_files}/{total_files} files\n")
    
    return {
        "files": result_files,
        "total": len(result_files)
    }