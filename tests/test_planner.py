"""Tests for the planner module."""

import pytest

from agent_loop.planner import Planner


def test_deterministic_planner_fixes_add():
    """Test that deterministic planner can fix addition bug."""
    planner = Planner(use_llm=False)
    
    broken_code = """def add(a, b):
    return a - b
"""
    
    error = "AssertionError: assert -1 == 5"
    
    fixed = planner.plan_fix(error, broken_code, "calculator.py")
    
    assert "return a + b" in fixed
    assert "return a - b" not in fixed


def test_deterministic_planner_no_api_key_required():
    """Test that deterministic planner works without API key."""
    planner = Planner(use_llm=False)
    
    assert planner.client is None
    
    broken_code = """def add(a, b):
    return a - b
"""
    
    error = "test_add failed"
    fixed = planner.plan_fix(error, broken_code, "calculator.py")
    
    assert isinstance(fixed, str)


def test_deterministic_planner_fixes_reverse_string():
    """Test that deterministic planner can fix reverse_string bug."""
    planner = Planner(use_llm=False)
    
    broken_code = """def reverse_string(s):
    return s
"""
    
    error = "AssertionError: assert 'hello' == 'olleh'"
    
    fixed = planner.plan_fix(error, broken_code, "string_reverser.py")
    
    assert "return s[::-1]" in fixed
    assert "return s\n" not in fixed


def test_llm_planner_requires_api_key():
    """Test that LLM planner requires API key."""
    import os
    
    old_key = os.environ.get("ANTHROPIC_API_KEY")
    if old_key:
        del os.environ["ANTHROPIC_API_KEY"]
    
    try:
        with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
            Planner(use_llm=True)
    finally:
        if old_key:
            os.environ["ANTHROPIC_API_KEY"] = old_key
