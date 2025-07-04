"""
Git utilities for retrieving file modification information from Git history.
"""

import subprocess
import os
from typing import List, Optional

# Empty tree hash for Git - used when no commits exist before the cutoff date
EMPTY_TREE_HASH = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def validate_repo(repo_path: str) -> bool:
    """
    Validate that the given path contains a Git repository.
    
    Args:
        repo_path: Path to the repository
        
    Returns:
        True if the path contains a .git directory
    """
    git_dir = os.path.join(repo_path, ".git")
    return os.path.isdir(git_dir) or os.path.isfile(git_dir)  # .git can be a file for worktrees


def get_base_commit(repo_path: str, since_iso: str) -> str:
    """
    Find the latest commit before the given cutoff date.
    
    Args:
        repo_path: Path to the Git repository
        since_iso: ISO-8601 date string (YYYY-MM-DDTHH:MM:SSZ)
        
    Returns:
        Commit hash, or empty tree hash if no commits exist before the cutoff
    """
    cmd = ["git", "-C", repo_path, "rev-list", "-1", f"--before={since_iso}", "HEAD"]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        commit_hash = result.stdout.strip()
        return commit_hash if commit_hash else EMPTY_TREE_HASH
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Failed to get base commit: {e.stderr.strip()}")


def list_changed_files(repo_path: str, base_commit: str) -> List[str]:
    """
    List all files that have changed between the base commit and HEAD.
    
    Args:
        repo_path: Path to the Git repository
        base_commit: Base commit hash to compare against
        
    Returns:
        List of file paths relative to repository root
    """
    cmd = ["git", "-C", repo_path, "diff", "--name-only", base_commit, "HEAD"]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        files = result.stdout.strip().splitlines()
        return [f for f in files if f]  # Filter out empty lines
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Failed to list changed files: {e.stderr.strip()}")


def last_commit_time(repo_path: str, file_path: str) -> Optional[str]:
    """
    Get the timestamp of the last commit that modified the given file.
    
    Args:
        repo_path: Path to the Git repository
        file_path: Path to the file relative to repository root
        
    Returns:
        ISO-8601 timestamp of the last commit, or None if no commits found
    """
    cmd = ["git", "-C", repo_path, "log", "-1", "--format=%cI", "--", file_path]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        timestamp = result.stdout.strip()
        return timestamp if timestamp else None
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Failed to get last commit time for {file_path}: {e.stderr.strip()}")


def get_file_absolute_path(repo_path: str, file_path: str) -> str:
    """
    Get the absolute path for a file relative to the repository root.
    
    Args:
        repo_path: Path to the Git repository
        file_path: Path to the file relative to repository root
        
    Returns:
        Absolute path to the file
    """
    return os.path.join(repo_path, file_path)


def file_exists_in_working_tree(repo_path: str, file_path: str) -> bool:
    """
    Check if a file exists in the current working tree.
    
    Args:
        repo_path: Path to the Git repository
        file_path: Path to the file relative to repository root
        
    Returns:
        True if file exists in working tree, False otherwise
    """
    absolute_path = get_file_absolute_path(repo_path, file_path)
    return os.path.isfile(absolute_path)


def check_git_available() -> bool:
    """
    Check if the git command is available in PATH.
    
    Returns:
        True if git is available, False otherwise
    """
    try:
        subprocess.run(["git", "--version"], check=True, capture_output=True, text=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False