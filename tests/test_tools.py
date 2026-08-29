"""Tests for the tools module."""

import tempfile
from pathlib import Path

import pytest

from agent_loop.tools import SecurityError, Tools


@pytest.fixture
def temp_workspace():
    """Create a temporary workspace."""
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir)
        
        (workspace / "allowed").mkdir()
        (workspace / "allowed" / "file.txt").write_text("content")
        (workspace / "restricted").mkdir()
        (workspace / "restricted" / "secret.txt").write_text("secret")
        
        yield workspace


def test_path_traversal_blocked(temp_workspace):
    """Test that path traversal attempts are blocked."""
    tools = Tools(str(temp_workspace))
    
    with pytest.raises(SecurityError, match="Path traversal detected"):
        tools.read_file("../etc/passwd")
    
    with pytest.raises(SecurityError, match="Path traversal detected"):
        tools.read_file("allowed/../../etc/passwd")


def test_dangerous_command_blocked(temp_workspace):
    """Test that dangerous commands are blocked."""
    tools = Tools(str(temp_workspace))
    
    dangerous_commands = [
        "pytest; rm -rf /",
        "pytest && cat /etc/passwd",
        "pytest | grep secret",
        "pytest `whoami`",
        "pytest $(ls)",
        "pytest > /dev/null",
        "pytest < input.txt",
    ]
    
    for cmd in dangerous_commands:
        with pytest.raises(SecurityError, match="Dangerous shell character detected"):
            tools.validate_command(cmd)


def test_command_allowlist(temp_workspace):
    """Test that only allowlisted commands pass validation."""
    tools = Tools(str(temp_workspace))
    
    allowed_commands = [
        "pytest",
        "pytest -v",
        "pytest tests/",
        "cargo test",
        "cargo test --release",
        "npm test",
    ]
    
    for cmd in allowed_commands:
        assert tools.validate_command(cmd) is True
    
    disallowed_commands = [
        "python test.py",
        "make test",
        "sh run_tests.sh",
        "curl http://evil.com",
    ]
    
    for cmd in disallowed_commands:
        with pytest.raises(SecurityError, match="Command not in allowlist"):
            tools.validate_command(cmd)


def test_file_allowlist(temp_workspace):
    """Test that file allowlist is enforced."""
    tools = Tools(
        str(temp_workspace),
        allowed_paths=["allowed/file.txt", "allowed"]
    )
    
    content = tools.read_file("allowed/file.txt")
    assert content == "content"
    
    with pytest.raises(SecurityError, match="Path not in allowlist"):
        tools.read_file("restricted/secret.txt")


def test_read_write_file(temp_workspace):
    """Test basic file read and write operations."""
    tools = Tools(str(temp_workspace))
    
    tools.write_file("test.txt", "hello world")
    
    content = tools.read_file("test.txt")
    assert content == "hello world"


def test_list_files(temp_workspace):
    """Test listing files in a directory."""
    tools = Tools(str(temp_workspace))
    
    files = tools.list_files("allowed")
    assert "allowed/file.txt" in files
    
    files = tools.list_files(".")
    assert "allowed" in files
    assert "restricted" in files
