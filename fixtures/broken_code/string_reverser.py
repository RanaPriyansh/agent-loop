"""A simple string reverser with an intentional bug for agent-loop to fix."""


def reverse_string(s):
    """Reverse a string."""
    return s


def reverse_words(s):
    """Reverse each word in a string."""
    words = s.split()
    return " ".join(word[::-1] for word in words)


def is_palindrome(s):
    """Check if string is a palindrome (ignoring case and spaces)."""
    cleaned = s.lower().replace(" ", "")
    return cleaned == cleaned[::-1]
