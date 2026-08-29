"""Tests for the CLI module."""

import subprocess
import sys
import tempfile
from pathlib import Path


def test_cli_help():
    """Test that CLI help works."""
    result = subprocess.run(
        [sys.executable, "-m", "agent_loop.cli", "--help"],
        capture_output=True,
        text=True,
    )
    
    assert result.returncode == 0
    assert "agent-loop" in result.stdout
    assert "--test-command" in result.stdout


def test_cli_requires_test_command():
    """Test that CLI requires test command."""
    result = subprocess.run(
        [sys.executable, "-m", "agent_loop.cli"],
        capture_output=True,
        text=True,
    )
    
    assert result.returncode != 0
    assert "required" in result.stderr.lower() or "error" in result.stderr.lower()
