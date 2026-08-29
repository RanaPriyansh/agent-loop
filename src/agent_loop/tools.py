"""Tools for agent-loop with workspace allowlist and command restrictions."""

import os
import re
from pathlib import Path
from typing import List, Optional


class SecurityError(Exception):
    """Raised when a security violation is detected."""
    pass


class Tools:
    """Tools with security allowlists for file and command operations."""
    
    ALLOWED_TEST_COMMANDS = [
        "pytest",
        "cargo test",
        "npm test",
    ]
    
    DANGEROUS_SHELL_CHARS = [";", "&", "|", "`", "$", "(", ")", "<", ">", "\n", "\r"]
    
    def __init__(self, workspace_root: str, allowed_paths: Optional[List[str]] = None):
        """Initialize tools with workspace root and optional path allowlist.
        
        Args:
            workspace_root: Root directory for workspace operations
            allowed_paths: List of allowed file paths relative to workspace_root.
                          If None, all paths under workspace_root are allowed.
        """
        self.workspace_root = Path(workspace_root).resolve()
        self.allowed_paths = allowed_paths
        
    def _validate_path(self, filepath: str) -> Path:
        """Validate and resolve a filepath against allowlist.
        
        Args:
            filepath: Path to validate
            
        Returns:
            Resolved absolute Path object
            
        Raises:
            SecurityError: If path traversal detected or path not in allowlist
        """
        try:
            full_path = (self.workspace_root / filepath).resolve()
        except (ValueError, OSError) as e:
            raise SecurityError(f"Invalid path: {e}")
        
        if not str(full_path).startswith(str(self.workspace_root)):
            raise SecurityError(f"Path traversal detected: {filepath}")
        
        if self.allowed_paths is not None:
            relative = full_path.relative_to(self.workspace_root)
            if str(relative) not in self.allowed_paths and not any(
                str(relative).startswith(allowed + "/") for allowed in self.allowed_paths
            ):
                raise SecurityError(f"Path not in allowlist: {filepath}")
        
        return full_path
    
    def list_files(self, directory: str = ".") -> List[str]:
        """List files in a directory within workspace.
        
        Args:
            directory: Directory path relative to workspace root
            
        Returns:
            List of file paths relative to workspace root
            
        Raises:
            SecurityError: If path validation fails
        """
        dir_path = self._validate_path(directory)
        
        if not dir_path.exists():
            return []
        
        if not dir_path.is_dir():
            raise SecurityError(f"Not a directory: {directory}")
        
        files = []
        for entry in dir_path.iterdir():
            relative = entry.relative_to(self.workspace_root)
            files.append(str(relative))
        
        return sorted(files)
    
    def read_file(self, filepath: str) -> str:
        """Read contents of a file within workspace.
        
        Args:
            filepath: File path relative to workspace root
            
        Returns:
            File contents as string
            
        Raises:
            SecurityError: If path validation fails
            FileNotFoundError: If file doesn't exist
        """
        full_path = self._validate_path(filepath)
        
        if not full_path.exists():
            raise FileNotFoundError(f"File not found: {filepath}")
        
        if not full_path.is_file():
            raise SecurityError(f"Not a file: {filepath}")
        
        return full_path.read_text()
    
    def write_file(self, filepath: str, content: str) -> None:
        """Write content to a file within workspace.
        
        Args:
            filepath: File path relative to workspace root
            content: Content to write
            
        Raises:
            SecurityError: If path validation fails
        """
        full_path = self._validate_path(filepath)
        
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content)
    
    def validate_command(self, command: str) -> bool:
        """Validate a command against allowlist and security checks.
        
        Args:
            command: Command string to validate
            
        Returns:
            True if command is allowed
            
        Raises:
            SecurityError: If command is not allowed or contains dangerous characters
        """
        command = command.strip()
        
        for char in self.DANGEROUS_SHELL_CHARS:
            if char in command:
                raise SecurityError(f"Dangerous shell character detected: {char}")
        
        # Check for python -m pytest pattern (including absolute paths to python)
        if "-m pytest" in command or "-m cargo" in command or "-m npm" in command:
            parts = command.split()
            if len(parts) >= 3 and parts[1] == "-m":
                module_name = parts[2]
                # Allow python/python3 -m pytest|cargo|npm
                if module_name in ["pytest", "cargo", "npm"]:
                    return True
        
        # Check for direct command allowlist
        allowed = any(
            command.startswith(allowed_cmd) 
            for allowed_cmd in self.ALLOWED_TEST_COMMANDS
        )
        
        if not allowed:
            command_base = command.split()[0] if command.split() else ""
            raise SecurityError(
                f"Command not in allowlist: {command_base}. "
                f"Allowed: {', '.join(self.ALLOWED_TEST_COMMANDS)} or <python> -m pytest"
            )
        
        return True
