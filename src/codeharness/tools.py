"""
Built-in tools for CodeHarness agent.

Provides file operations, shell execution, git operations,
and project scanning capabilities.
"""

import os
import subprocess
import glob
from pathlib import Path
from typing import Any, Dict, List, Optional


TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "file_read",
            "description": "Read the contents of a file. Returns the file content as text.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Absolute or relative path to the file to read.",
                    },
                    "offset": {
                        "type": "integer",
                        "description": "Line number to start reading from (1-based). Default: 1.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of lines to read. Default: 200.",
                    },
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "file_write",
            "description": "Write content to a file. Creates parent directories if needed. Overwrites existing content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Absolute or relative path to the file to write.",
                    },
                    "content": {
                        "type": "string",
                        "description": "Content to write to the file.",
                    },
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "file_list",
            "description": "List files and directories at a given path. Returns directory contents.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Directory path to list. Defaults to current directory.",
                    },
                    "pattern": {
                        "type": "string",
                        "description": "Glob pattern to filter files (e.g., '*.py').",
                    },
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "shell_exec",
            "description": "Execute a shell command and return its output. Use for running builds, tests, git commands, etc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Shell command to execute.",
                    },
                    "cwd": {
                        "type": "string",
                        "description": "Working directory for the command. Defaults to current directory.",
                    },
                    "timeout": {
                        "type": "integer",
                        "description": "Timeout in seconds. Default: 60.",
                    },
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "project_scan",
            "description": "Scan the current project directory to understand its structure. Returns file tree and key file contents.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Project root path. Defaults to current directory.",
                    },
                    "max_depth": {
                        "type": "integer",
                        "description": "Maximum directory depth to scan. Default: 3.",
                    },
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Search for a text pattern across files in the project. Returns matching lines with file paths.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {
                        "type": "string",
                        "description": "Text pattern or regex to search for.",
                    },
                    "file_pattern": {
                        "type": "string",
                        "description": "File glob pattern to filter (e.g., '*.py'). Default: all files.",
                    },
                    "path": {
                        "type": "string",
                        "description": "Root path to search in. Defaults to current directory.",
                    },
                },
                "required": ["pattern"],
            },
        },
    },
]


class ToolExecutor:
    """Executes built-in tools for the coding agent."""

    def __init__(self, working_dir: str = ".", max_file_size: int = 50000):
        self.working_dir = Path(working_dir).resolve()
        self.max_file_size = max_file_size

    def execute(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Execute a tool by name with given arguments."""
        handler = getattr(self, f"_tool_{tool_name}", None)
        if handler is None:
            return f"Error: Unknown tool '{tool_name}'"

        try:
            return handler(arguments)
        except Exception as e:
            return f"Error executing {tool_name}: {str(e)}"

    def _resolve_path(self, path: str) -> Path:
        """Resolve a path relative to working directory."""
        p = Path(path)
        if not p.is_absolute():
            p = self.working_dir / p
        return p.resolve()

    def _tool_file_read(self, args: Dict[str, Any]) -> str:
        """Read file contents."""
        path = self._resolve_path(args["path"])
        if not path.exists():
            return f"Error: File not found: {path}"

        if path.is_dir():
            return f"Error: {path} is a directory, not a file"

        if path.stat().st_size > self.max_file_size:
            return f"Error: File too large ({path.stat().st_size} bytes). Max: {self.max_file_size} bytes."

        try:
            offset = args.get("offset", 1) - 1  # Convert to 0-based
            limit = args.get("limit", 200)

            with open(path, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()

            total_lines = len(lines)
            selected = lines[offset:offset + limit]
            content = "".join(selected)

            header = f"File: {path} (lines {offset+1}-{min(offset+limit, total_lines)} of {total_lines})\n"
            header += "=" * 60 + "\n"
            return header + content
        except Exception as e:
            return f"Error reading file: {str(e)}"

    def _tool_file_write(self, args: Dict[str, Any]) -> str:
        """Write content to a file."""
        path = self._resolve_path(args["path"])
        content = args.get("content", "")

        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            return f"Successfully wrote {len(content)} characters to {path}"
        except Exception as e:
            return f"Error writing file: {str(e)}"

    def _tool_file_list(self, args: Dict[str, Any]) -> str:
        """List directory contents."""
        path = self._resolve_path(args.get("path", "."))
        pattern = args.get("pattern")

        if not path.exists():
            return f"Error: Path not found: {path}"

        if path.is_file():
            return f"{path} (file, {path.stat().st_size} bytes)"

        try:
            entries = []
            if pattern:
                matches = list(path.glob(pattern))
                for m in sorted(matches)[:100]:
                    if m.is_dir():
                        entries.append(f"  📁 {m.name}/")
                    else:
                        size = m.stat().st_size
                        entries.append(f"  📄 {m.name} ({size} bytes)")
            else:
                for entry in sorted(path.iterdir()):
                    # Skip hidden files and common ignored dirs
                    if entry.name.startswith(".") or entry.name in ("__pycache__", "node_modules"):
                        continue
                    if entry.is_dir():
                        entries.append(f"  📁 {entry.name}/")
                    else:
                        size = entry.stat().st_size
                        entries.append(f"  📄 {entry.name} ({size} bytes)")

            header = f"Directory: {path}\n"
            if entries:
                return header + "\n".join(entries)
            return header + "  (empty)"
        except PermissionError:
            return f"Error: Permission denied: {path}"

    def _tool_shell_exec(self, args: Dict[str, Any]) -> str:
        """Execute a shell command."""
        command = args["command"]
        cwd = args.get("cwd", str(self.working_dir))
        timeout = args.get("timeout", 60)

        # Safety check - warn about destructive commands
        dangerous_patterns = ["rm -rf /", "mkfs", "dd if=", ":(){ :|:& };:"]
        for pattern in dangerous_patterns:
            if pattern in command:
                return f"⚠️  Blocked dangerous command detected: {pattern}"

        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=cwd,
            )

            output = ""
            if result.stdout:
                output += result.stdout
            if result.stderr:
                output += f"\n[stderr]\n{result.stderr}"

            if not output.strip():
                output = "(no output)"

            return f"[exit code: {result.returncode}]\n{output}"
        except subprocess.TimeoutExpired:
            return f"Error: Command timed out after {timeout}s"
        except Exception as e:
            return f"Error executing command: {str(e)}"

    def _tool_project_scan(self, args: Dict[str, Any]) -> str:
        """Scan project structure."""
        path = self._resolve_path(args.get("path", "."))
        max_depth = args.get("max_depth", 3)

        if not path.exists():
            return f"Error: Path not found: {path}"

        tree_lines = [f"Project: {path.name}"]
        tree_lines.append("=" * 60)

        # Build file tree
        ignore_dirs = {".git", "__pycache__", "node_modules", ".venv", "venv",
                       "dist", "build", ".codeharness", ".idea", ".vscode",
                       "target", ".next", ".nuxt"}

        important_files = {
            "README.md", "package.json", "pyproject.toml", "setup.py",
            "requirements.txt", "Cargo.toml", "go.mod", "Makefile",
            "Dockerfile", "docker-compose.yml", ".env.example",
            "tsconfig.json", "webpack.config.js", "vite.config.js",
        }

        file_count = 0
        key_files = []

        def walk(current: Path, depth: int, prefix: str = ""):
            nonlocal file_count
            if depth > max_depth:
                return

            try:
                entries = sorted(current.iterdir(), key=lambda e: (not e.is_dir(), e.name.lower()))
            except PermissionError:
                return

            # Filter ignored
            entries = [e for e in entries if e.name not in ignore_dirs and not e.name.startswith(".")]

            for i, entry in enumerate(entries):
                is_last = i == len(entries) - 1
                connector = "└── " if is_last else "├── "
                child_prefix = "    " if is_last else "│   "

                if entry.is_dir():
                    tree_lines.append(f"{prefix}{connector}📁 {entry.name}/")
                    walk(entry, depth + 1, prefix + child_prefix)
                else:
                    file_count += 1
                    size = entry.stat().st_size
                    size_str = f" ({self._format_size(size)})" if size > 0 else ""
                    tree_lines.append(f"{prefix}{connector}📄 {entry.name}{size_str}")
                    if entry.name in important_files:
                        key_files.append(entry)

        walk(path, 0)
        tree_lines.append(f"\nTotal: {file_count} files")

        # Read key files (brief)
        if key_files:
            tree_lines.append("\n--- Key Files ---")
            for kf in key_files[:5]:
                try:
                    with open(kf, "r", encoding="utf-8", errors="replace") as f:
                        content = f.read(500)
                    tree_lines.append(f"\n📄 {kf.name}:")
                    tree_lines.append("  " + content.replace("\n", "\n  ")[:300])
                except Exception:
                    pass

        return "\n".join(tree_lines)

    def _tool_search_files(self, args: Dict[str, Any]) -> str:
        """Search for text pattern in files."""
        pattern = args["pattern"]
        file_pattern = args.get("file_pattern", "*")
        search_path = self._resolve_path(args.get("path", "."))

        if not search_path.exists():
            return f"Error: Path not found: {search_path}"

        results = []
        files_searched = 0
        max_results = 50

        try:
            for filepath in search_path.rglob(file_pattern):
                if filepath.is_dir() or filepath.stat().st_size > self.max_file_size:
                    continue
                # Skip binary and hidden
                if any(part.startswith(".") for part in filepath.parts):
                    continue
                if filepath.suffix in (".pyc", ".so", ".dll", ".exe", ".bin", ".png", ".jpg"):
                    continue

                files_searched += 1
                try:
                    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                        for line_num, line in enumerate(f, 1):
                            if pattern.lower() in line.lower():
                                results.append(
                                    f"{filepath.relative_to(search_path)}:{line_num}: {line.strip()[:120]}"
                                )
                                if len(results) >= max_results:
                                    break
                except Exception:
                    continue

                if len(results) >= max_results:
                    break
        except Exception as e:
            return f"Error searching files: {str(e)}"

        if not results:
            return f"Pattern '{pattern}' not found (searched {files_searched} files)"

        header = f"Found {len(results)} matches for '{pattern}' (searched {files_searched} files):\n"
        return header + "\n".join(results)

    @staticmethod
    def _format_size(size: int) -> str:
        """Format file size in human-readable format."""
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f}{unit}"
            size /= 1024
        return f"{size:.1f}TB"
