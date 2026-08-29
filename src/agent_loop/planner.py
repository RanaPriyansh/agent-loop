"""Planner for agent-loop with deterministic default and optional LLM."""

import os
from typing import Optional


class Planner:
    """Planner that generates fixes. Deterministic by default, optional LLM mode."""
    
    def __init__(self, use_llm: bool = False):
        """Initialize planner.
        
        Args:
            use_llm: If True, use Anthropic API (requires ANTHROPIC_API_KEY).
                     If False (default), use deterministic planning.
        """
        self.use_llm = use_llm
        
        if use_llm:
            api_key = os.environ.get("ANTHROPIC_API_KEY")
            if not api_key:
                raise ValueError(
                    "ANTHROPIC_API_KEY environment variable required for LLM mode"
                )
            try:
                import anthropic
                self.client = anthropic.Anthropic(api_key=api_key)
            except ImportError:
                raise ImportError(
                    "anthropic package required for LLM mode. "
                    "Install with: pip install anthropic"
                )
        else:
            self.client = None
    
    def plan_fix(self, error_output: str, file_content: str, filepath: str) -> str:
        """Generate a fix plan based on error output and file content.
        
        Args:
            error_output: Test failure or error message
            file_content: Current content of the file to fix
            filepath: Path to the file being fixed
            
        Returns:
            Fixed file content
        """
        if self.use_llm:
            return self._plan_with_llm(error_output, file_content, filepath)
        else:
            return self._plan_deterministic(error_output, file_content, filepath)
    
    def _plan_deterministic(
        self, error_output: str, file_content: str, filepath: str
    ) -> str:
        """Deterministic planning for common patterns.
        
        This handles simple, predictable fixes without requiring an API.
        """
        if filepath.endswith('.py'):
            lines = file_content.split('\n')
            fixed_lines = []
            current_function = None
            
            for i, line in enumerate(lines):
                fixed_line = line
                
                if 'def add(' in line:
                    current_function = 'add'
                elif 'def subtract(' in line:
                    current_function = 'subtract'
                elif 'def multiply(' in line:
                    current_function = 'multiply'
                elif 'def divide(' in line:
                    current_function = 'divide'
                elif 'def reverse_string(' in line:
                    current_function = 'reverse_string'
                elif line.strip().startswith('def '):
                    current_function = None
                
                if current_function == 'add' and 'return a - b' in line:
                    fixed_line = line.replace('return a - b', 'return a + b')
                elif current_function == 'subtract' and 'return a + b' in line:
                    fixed_line = line.replace('return a + b', 'return a - b')
                elif current_function == 'multiply' and 'return a / b' in line:
                    fixed_line = line.replace('return a / b', 'return a * b')
                elif current_function == 'divide' and 'return a * b' in line:
                    fixed_line = line.replace('return a * b', 'return a / b')
                elif current_function == 'reverse_string' and 'return s' in line and 'return s[' not in line:
                    fixed_line = line.replace('return s', 'return s[::-1]')
                
                fixed_lines.append(fixed_line)
            
            return '\n'.join(fixed_lines)
        
        return file_content
    
    def _plan_with_llm(
        self, error_output: str, file_content: str, filepath: str
    ) -> str:
        """Use LLM to generate fix plan."""
        prompt = f"""Fix the code in {filepath} based on this error:

{error_output}

Current file content:
```python
{file_content}
```

Respond with ONLY the corrected file content, no explanations."""
        
        message = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt}]
        )
        
        response_text = message.content[0].text
        
        if "```python" in response_text:
            response_text = response_text.split("```python")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()
        
        return response_text
