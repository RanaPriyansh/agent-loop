"""Tests for the agent module."""

import json
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

from agent_loop.agent import Agent


@pytest.fixture
def temp_workspace():
    """Create a temporary workspace for testing."""
    tmpdir = tempfile.mkdtemp()
    workspace = Path(tmpdir)
    
    broken_code_dir = workspace / "fixtures" / "broken_code"
    broken_code_dir.mkdir(parents=True)
    
    calc_file = broken_code_dir / "calculator.py"
    calc_file.write_text("""def add(a, b):
    return a - b

def subtract(a, b):
    return a - b
""")
    
    test_file = broken_code_dir / "test_calculator.py"
    test_file.write_text("""import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from calculator import add, subtract

def test_add():
    assert add(2, 3) == 5

def test_subtract():
    assert subtract(5, 3) == 2
""")
    
    yield workspace
    
    shutil.rmtree(tmpdir)


def test_agent_fixes_broken_code(temp_workspace):
    """Test that agent can fix broken calculator code."""
    agent = Agent(
        workspace_root=str(temp_workspace),
        test_command=f"{sys.executable} -m pytest fixtures/broken_code/test_calculator.py -v",
        target_files=["fixtures/broken_code/calculator.py"],
        audit_log_path="test_audit.jsonl",
        use_llm=False,
    )
    
    result = agent.run()
    
    assert result["success"] is True
    assert result["iterations"] <= Agent.MAX_ITERATIONS
    
    audit_log = temp_workspace / "test_audit.jsonl"
    assert audit_log.exists()
    
    with open(audit_log) as f:
        events = [json.loads(line) for line in f]
    
    assert any(e["event_type"] == "agent_start" for e in events)
    assert any(e["event_type"] == "fix_applied" for e in events)
    assert any(e["event_type"] == "agent_complete" for e in events)


def test_agent_stops_on_max_iterations(temp_workspace):
    """Test that agent stops when planner can't make changes."""
    calc_file = temp_workspace / "fixtures" / "broken_code" / "calculator.py"
    calc_file.write_text("""def add(a, b):
    return "unfixable"
""")
    
    agent = Agent(
        workspace_root=str(temp_workspace),
        test_command=f"{sys.executable} -m pytest fixtures/broken_code/test_calculator.py",
        target_files=["fixtures/broken_code/calculator.py"],
        audit_log_path="test_audit.jsonl",
        use_llm=False,
    )
    
    result = agent.run()
    
    assert result["success"] is False
    # Either planner produces no changes, or repeated failure, both are valid stops
    assert result["iterations"] <= Agent.MAX_ITERATIONS


def test_audit_log_created(temp_workspace):
    """Test that audit log is created and contains expected entries."""
    agent = Agent(
        workspace_root=str(temp_workspace),
        test_command=f"{sys.executable} -m pytest fixtures/broken_code/test_calculator.py",
        target_files=["fixtures/broken_code/calculator.py"],
        audit_log_path="test_audit.jsonl",
        use_llm=False,
    )
    
    agent.run()
    
    audit_log = temp_workspace / "test_audit.jsonl"
    assert audit_log.exists()
    
    with open(audit_log) as f:
        events = [json.loads(line) for line in f]
    
    assert len(events) > 0
    
    event_types = {e["event_type"] for e in events}
    assert "agent_start" in event_types
    assert "test_run" in event_types
