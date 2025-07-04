#!/usr/bin/env python3
"""
HTTP server for the getFilesModifiedSince MCP tool.
"""

import json
import sys
import traceback
from wsgiref.simple_server import make_server
from urllib.parse import parse_qs

from .core import get_files_modified_since


def application(environ, start_response):
    """
    WSGI application for handling HTTP requests.
    
    Args:
        environ: WSGI environment dictionary
        start_response: WSGI start_response callable
        
    Returns:
        Response body as list of bytes
    """
    method = environ.get('REQUEST_METHOD', 'GET')
    path = environ.get('PATH_INFO', '/')
    
    # Only handle POST requests to /getFilesModifiedSince
    if method != 'POST' or path != '/getFilesModifiedSince':
        start_response('404 Not Found', [
            ('Content-Type', 'application/json'),
            ('Access-Control-Allow-Origin', '*')
        ])
        return [json.dumps({"error": "Endpoint not found"}).encode('utf-8')]
    
    try:
        # Read request body
        content_length = int(environ.get('CONTENT_LENGTH', '0'))
        if content_length == 0:
            start_response('400 Bad Request', [
                ('Content-Type', 'application/json'),
                ('Access-Control-Allow-Origin', '*')
            ])
            return [json.dumps({"error": "Empty request body"}).encode('utf-8')]
        
        request_body = environ['wsgi.input'].read(content_length)
        
        # Parse JSON request
        try:
            request_data = json.loads(request_body.decode('utf-8'))
        except json.JSONDecodeError:
            start_response('400 Bad Request', [
                ('Content-Type', 'application/json'),
                ('Access-Control-Allow-Origin', '*')
            ])
            return [json.dumps({"error": "Invalid JSON in request body"}).encode('utf-8')]
        
        # Extract required parameters
        since = request_data.get('since')
        repo_path = request_data.get('repo_path')
        
        # Extract optional token counting parameters
        include_tokens = request_data.get('include_tokens', True)
        max_file_size = request_data.get('max_file_size', 10 * 1024 * 1024)
        skip_binary = request_data.get('skip_binary', True)
        
        if not since:
            start_response('400 Bad Request', [
                ('Content-Type', 'application/json'),
                ('Access-Control-Allow-Origin', '*')
            ])
            return [json.dumps({"error": "Missing 'since' parameter"}).encode('utf-8')]
        
        if not repo_path:
            start_response('400 Bad Request', [
                ('Content-Type', 'application/json'),
                ('Access-Control-Allow-Origin', '*')
            ])
            return [json.dumps({"error": "Missing 'repo_path' parameter"}).encode('utf-8')]
        
        # Process the request
        result = get_files_modified_since(
            since=since,
            repo_path=repo_path,
            progress_callback=lambda *_: None,  # Disable progress output for HTTP
            include_tokens=include_tokens,
            max_file_size=max_file_size,
            skip_binary=skip_binary
        )
        
        # Return successful response
        start_response('200 OK', [
            ('Content-Type', 'application/json'),
            ('Access-Control-Allow-Origin', '*')
        ])
        return [json.dumps(result).encode('utf-8')]
        
    except ValueError as e:
        # Client error (400)
        start_response('400 Bad Request', [
            ('Content-Type', 'application/json'),
            ('Access-Control-Allow-Origin', '*')
        ])
        return [json.dumps({"error": str(e)}).encode('utf-8')]
        
    except RuntimeError as e:
        # Server error (500)
        start_response('500 Internal Server Error', [
            ('Content-Type', 'application/json'),
            ('Access-Control-Allow-Origin', '*')
        ])
        return [json.dumps({"error": str(e)}).encode('utf-8')]
        
    except Exception as e:
        # Unexpected error (500)
        start_response('500 Internal Server Error', [
            ('Content-Type', 'application/json'),
            ('Access-Control-Allow-Origin', '*')
        ])
        error_msg = f"Unexpected error: {str(e)}"
        print(f"Server error: {error_msg}", file=sys.stderr)
        print(traceback.format_exc(), file=sys.stderr)
        return [json.dumps({"error": error_msg}).encode('utf-8')]


def main():
    """Main entry point for the server."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="HTTP server for getFilesModifiedSince MCP tool"
    )
    parser.add_argument(
        "host",
        nargs="?",
        default="127.0.0.1",
        help="Host to bind to (default: 127.0.0.1)"
    )
    parser.add_argument(
        "port",
        nargs="?",
        type=int,
        default=8080,
        help="Port to bind to (default: 8080)"
    )
    
    args = parser.parse_args()
    
    # Create and start the server
    server = make_server(args.host, args.port, application)
    print(f"Starting server on {args.host}:{args.port}")
    print(f"Endpoint: http://{args.host}:{args.port}/getFilesModifiedSince")
    print("Press Ctrl+C to stop")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped")


if __name__ == "__main__":
    main()