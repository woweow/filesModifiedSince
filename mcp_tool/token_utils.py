"""
Token estimation utilities for file content analysis.
"""

import os
from typing import Optional, Tuple


def is_binary_file(file_path: str, sample_size: int = 8192) -> bool:
    """
    Detect if a file is binary by checking for null bytes in a sample.
    
    Args:
        file_path: Path to the file to check
        sample_size: Number of bytes to sample for detection
        
    Returns:
        True if file appears to be binary, False otherwise
    """
    try:
        with open(file_path, 'rb') as f:
            sample = f.read(sample_size)
            return b'\x00' in sample
    except (OSError, IOError):
        # If we can't read the file, assume it's binary to be safe
        return True


def read_file_content(file_path: str, max_size: int = 10 * 1024 * 1024) -> Optional[str]:
    """
    Read file content with size limits and encoding detection.
    
    Args:
        file_path: Path to the file to read
        max_size: Maximum file size to read (default 10MB)
        
    Returns:
        File content as string, or None if file can't be read or is too large
    """
    try:
        # Check file size first
        file_size = os.path.getsize(file_path)
        if file_size > max_size:
            return None
            
        # Check if file is binary
        if is_binary_file(file_path):
            return None
            
        # Try to read with UTF-8 first, fallback to other encodings
        encodings = ['utf-8', 'utf-8-sig', 'latin1', 'cp1252']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
                
        # If all encodings fail, return None
        return None
        
    except (OSError, IOError):
        return None


def estimate_tokens_from_text(text: str, method: str = 'chars') -> int:
    """
    Estimate token count from text content.
    
    Args:
        text: Text content to analyze
        method: Estimation method ('chars', 'words', 'combined')
        
    Returns:
        Estimated token count
    """
    if not text:
        return 0
    
    if method == 'chars':
        # Character-based: approximately 4 characters per token
        return len(text) // 4
    elif method == 'words':
        # Word-based: approximately 1.33 tokens per word
        words = len(text.split())
        return int(words * 1.33)
    elif method == 'combined':
        # Use the average of both methods
        char_estimate = len(text) // 4
        word_estimate = int(len(text.split()) * 1.33)
        return (char_estimate + word_estimate) // 2
    else:
        # Default to character-based
        return len(text) // 4


def estimate_file_tokens(file_path: str, max_size: int = 10 * 1024 * 1024) -> Tuple[int, str]:
    """
    Estimate token count for a file.
    
    Args:
        file_path: Path to the file
        max_size: Maximum file size to process
        
    Returns:
        Tuple of (estimated_tokens, status_message)
        Status can be: 'ok', 'binary', 'too_large', 'read_error'
    """
    try:
        # Check file size
        file_size = os.path.getsize(file_path)
        if file_size > max_size:
            return 0, 'too_large'
            
        # Check if binary
        if is_binary_file(file_path):
            return 0, 'binary'
            
        # Read content and estimate tokens
        content = read_file_content(file_path, max_size)
        if content is None:
            return 0, 'read_error'
            
        tokens = estimate_tokens_from_text(content)
        return tokens, 'ok'
        
    except (OSError, IOError):
        return 0, 'read_error'