"""Tests for string_reverser that will initially fail due to the bug."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from string_reverser import reverse_string, reverse_words, is_palindrome


def test_reverse_string():
    """Test string reversal."""
    assert reverse_string("hello") == "olleh"
    assert reverse_string("") == ""
    assert reverse_string("a") == "a"
    assert reverse_string("python") == "nohtyp"


def test_reverse_words():
    """Test word reversal."""
    assert reverse_words("hello world") == "olleh dlrow"
    assert reverse_words("a") == "a"
    assert reverse_words("") == ""


def test_is_palindrome():
    """Test palindrome check."""
    assert is_palindrome("racecar") is True
    assert is_palindrome("hello") is False
    assert is_palindrome("A man a plan a canal Panama") is True
