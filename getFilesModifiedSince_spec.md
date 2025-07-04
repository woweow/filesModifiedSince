# getFilesModifiedSince – MCP Server Project Specification

## 1. Overview
Create a lightweight MCP server exposing a single tool **`getFilesModifiedSince`**.  
Given a cutoff date and a repository path, it returns all files whose *last Git commit* is more recent than the cutoff. A minimal CLI wrapper is included for local testing.

---

## 2. High‑Level Requirements

| ID | Requirement |
|----|-------------|
| **R1** | Must read from **Git history**, not raw filesystem mtime. |
| **R2** | Must walk the repo **recursively**. |
| **R3** | Accept cutoff date in **ISO‑8601** UTC (`YYYY‑MM‑DDThh:mm:ssZ`). |
| **R4** | Return a **JSON array** of `{ path, last_commit_iso }` (relative to repo root). |
| **R5** | Provide an **HTTP JSON API** (MCP server) plus a thin **CLI** wrapper for manual use. |
| **R6** | Log progress to **stdout** replacing a single line (`\r`) if stdout is a TTY; else print every 10 files. |
| **R7** | Zero non‑standard runtime deps; use only Python 3.11 stdlib. |
| **R8** | Must run on Linux and macOS. |
| **R9** | Treat symlinks as ordinary files (Git already stores them as blobs or link entries). |
| **R10** | Package as a single Docker‑compatible directory with `requirements.txt` empty. |

---

## 3. API Design

### 3.1 HTTP Endpoint (MCP)

```http
POST /getFilesModifiedSince
Content-Type: application/json

{
  "since": "2025-07-01T00:00:00Z",
  "repo_path": "/path/to/cloned/repo"
}
```

**Success – 200**

```json
{
  "files": [
    { "path": "src/foo.py", "last_commit_iso": "2025-07-03T18:12:44Z" },
    { "path": "README.md",  "last_commit_iso": "2025-07-02T09:01:10Z" }
  ],
  "total": 2
}
```

**Failure – 4xx / 5xx**

```json
{ "error": "Human‑readable message" }
```

### 3.2 CLI Wrapper

```bash
python -m mcp_tool.get_files_modified_since   --since 2025-07-01T00:00:00Z   --repo /path/to/repo
```

Outputs identical JSON to stdout, with progress bar if interactive.

---

## 4. Data Flow & Internal Logic

1. **Validate inputs**  
   - Confirm `repo_path` exists and contains a `.git` directory.  
   - Parse `since` using `datetime.datetime.strptime` with `%Y-%m-%dT%H:%M:%SZ`.

2. **Locate cutoff commit**  
   ```bash
   git -C <repo> rev-list -1 --before=<since> HEAD
   ```
   If none, use the empty tree hash.

3. **Diff vs HEAD**  
   ```bash
   git -C <repo> diff --name-only <base_commit> HEAD
   ```

4. **Get last‑commit timestamp per file**  
   ```bash
   git -C <repo> log -1 --format=%cI -- <file>
   ```

5. **Streaming progress**  
   - Total count = diff line count.  
   - If `sys.stdout.isatty()` → update single line: `\rChecked X/Y files`.  
   - Else → print every 10 files.  
   - Send progress to **stderr** so JSON on stdout stays clean.

6. **Return / print JSON** as specified.

---

## 5. Directory Layout

```
mcp-files-modified/
├── mcp_tool/
│   ├── __init__.py
│   ├── server.py          # WSGI HTTP server (stdlib)
│   ├── cli.py             # argparse entry
│   └── git_utils.py       # subprocess helpers
├── Dockerfile             # FROM python:3.11-slim
├── requirements.txt       # empty
└── README.md
```

---

## 6. Key Modules – Pseudocode

### 6.1 `git_utils.py`

```python
def get_base_commit(repo, since_iso):
    cmd = ["git", "-C", repo, "rev-list", "-1", f"--before={since_iso}", "HEAD"]
    return run(cmd).stdout.strip() or EMPTY_TREE_HASH

def list_changed_files(repo, base_commit):
    cmd = ["git", "-C", repo, "diff", "--name-only", base_commit, "HEAD"]
    return run(cmd).stdout.splitlines()

def last_commit_time(repo, path):
    cmd = ["git", "-C", repo, "log", "-1", "--format=%cI", "--", path]
    return run(cmd).stdout.strip()
```

### 6.2 `server.py`

```python
def application(environ, start_response):
    if environ["PATH_INFO"] != "/getFilesModifiedSince":
        start_response("404 Not Found", [])
        return [b'']
    req = json.loads(environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH", 0))))
    result = core_get_files(...)
    start_response("200 OK", [("Content-Type", "application/json")])
    return [json.dumps(result).encode()]
```

### 6.3 `cli.py`

```python
if __name__ == "__main__":
    args = parse_args()
    data = core_get_files(...)
    print(json.dumps(data, indent=2))
```

---

## 7. Progress Output Details

- **TTY mode**  
  ```
  Checked 42/75 files
  ```
  (carriage‑return keeps cursor on the same line).

- **Non‑TTY mode**  
  Prints when `(count % 10) == 0`.

Both go to **stderr**.

---

## 8. Error Handling

| Condition                                | HTTP | Message |
|------------------------------------------|------|---------|
| Missing repo / not a Git repo            | 400  | `repo_path must contain a .git directory` |
| Bad date format                          | 400  | `since must be ISO‑8601 UTC` |
| Git executable not found                 | 500  | `git not available in PATH` |
| Git command errors                       | 500  | stderr from Git (truncated) |

---

## 9. Packaging & Deployment

- **Docker**

  ```dockerfile
  FROM python:3.11-slim
  RUN apt-get update && apt-get install -y git
  COPY . /app
  WORKDIR /app
  CMD ["python", "-m", "mcp_tool.server", "0.0.0.0", "8080"]
  ```

- **Artifact**  
  - Publish Docker image to internal registry.  
  - Or `pip install . && mcp-files-server` on a host with Git.

---

## 10. Testing Strategy

1. **Unit tests** (`unittest.mock` to fake `subprocess.run`).  
2. **Integration test** cloning a small public repo.  
3. **CLI smoke test**: progress bar under TTY vs redirected stdout.  
4. **Container test**: server starts and responds.

---

## 11. Security Considerations

- Inputs local; limited to host file permissions.  
- Git follows symlinks by design; no extra work needed.  
- Use `subprocess.run([...], check=True)` – avoid shell=True.

---

## 12. Future Enhancements (Out of Scope)

- Pattern filters (`include`, `exclude`)  
- Additional time formats (e.g., “2 days ago”) using `dateutil`  
- WebSocket streaming progress  
- File size limits / chunked payloads for huge diffs
