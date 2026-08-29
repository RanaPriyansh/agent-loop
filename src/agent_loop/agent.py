"""Core agent with bounded self-correct loop."""

import json
import subprocess
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .planner import Planner
from .tools import Tools


class Agent:
    """Agent that runs bounded self-correct loop to fix code."""
    
    MAX_ITERATIONS = 8
    
    def __init__(
        self,
        workspace_root: str,
        test_command: str,
        target_files: Optional[List[str]] = None,
        audit_log_path: str = "agent_audit.jsonl",
        use_llm: bool = False,
    ):
        """Initialize agent.
        
        Args:
            workspace_root: Root directory for workspace operations
            test_command: Test command to run (must be in allowlist)
            target_files: List of files agent can modify (relative to workspace_root)
            audit_log_path: Path for append-only JSONL audit log
            use_llm: Whether to use LLM planner (requires ANTHROPIC_API_KEY)
        """
        self.workspace_root = Path(workspace_root).resolve()
        self.test_command = test_command
        self.target_files = target_files
        self.audit_log_path = self.workspace_root / audit_log_path
        
        self.tools = Tools(str(self.workspace_root), allowed_paths=target_files)
        self.planner = Planner(use_llm=use_llm)
        
        self.tools.validate_command(test_command)
        
        self.audit_log_path.parent.mkdir(parents=True, exist_ok=True)
    
    def _log_event(self, event_type: str, data: Dict) -> None:
        """Append event to audit log as JSONL.
        
        Args:
            event_type: Type of event (e.g., 'iteration', 'test_run', 'fix_applied')
            data: Event data to log
        """
        entry = {
            "timestamp": time.time(),
            "event_type": event_type,
            "data": data,
        }
        
        with open(self.audit_log_path, "a") as f:
            f.write(json.dumps(entry) + "\n")
    
    def _clear_python_cache(self) -> None:
        """Clear Python bytecode cache to ensure fresh imports."""
        import shutil
        
        for pycache_dir in self.workspace_root.rglob("__pycache__"):
            try:
                shutil.rmtree(pycache_dir)
            except Exception:
                pass
    
    def _run_tests(self) -> Tuple[bool, str]:
        """Run test command and return results.
        
        Returns:
            Tuple of (success: bool, output: str)
        """
        self._clear_python_cache()
        
        try:
            result = subprocess.run(
                self.test_command,
                shell=True,
                cwd=str(self.workspace_root),
                capture_output=True,
                text=True,
                timeout=30,
                env={**subprocess.os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            )
            
            output = result.stdout + result.stderr
            success = result.returncode == 0
            
            self._log_event("test_run", {
                "command": self.test_command,
                "returncode": result.returncode,
                "success": success,
                "output": output,
            })
            
            return success, output
            
        except subprocess.TimeoutExpired:
            output = "Test command timed out after 30 seconds"
            self._log_event("test_run", {
                "command": self.test_command,
                "error": "timeout",
                "output": output,
            })
            return False, output
        except Exception as e:
            output = f"Error running tests: {str(e)}"
            self._log_event("test_run", {
                "command": self.test_command,
                "error": str(e),
                "output": output,
            })
            return False, output
    
    def run(self) -> Dict:
        """Run the bounded self-correct loop.
        
        Returns:
            Dictionary with results including success status, iterations, and final state
        """
        self._log_event("agent_start", {
            "workspace_root": str(self.workspace_root),
            "test_command": self.test_command,
            "max_iterations": self.MAX_ITERATIONS,
        })
        
        previous_errors = []
        
        for iteration in range(1, self.MAX_ITERATIONS + 1):
            self._log_event("iteration_start", {"iteration": iteration})
            
            success, test_output = self._run_tests()
            
            if success:
                result = {
                    "success": True,
                    "iterations": iteration,
                    "message": f"Tests passed after {iteration} iteration(s)",
                }
                self._log_event("agent_complete", result)
                return result
            
            if test_output in previous_errors:
                result = {
                    "success": False,
                    "iterations": iteration,
                    "message": "Repeated failure detected, stopping",
                    "error": test_output,
                }
                self._log_event("agent_complete", result)
                return result
            
            previous_errors.append(test_output)
            
            target_file = self._identify_target_file(test_output)
            if not target_file:
                result = {
                    "success": False,
                    "iterations": iteration,
                    "message": "Could not identify target file to fix",
                    "error": test_output,
                }
                self._log_event("agent_complete", result)
                return result
            
            try:
                current_content = self.tools.read_file(target_file)
                fixed_content = self.planner.plan_fix(
                    test_output, current_content, target_file
                )
                
                if fixed_content != current_content:
                    self.tools.write_file(target_file, fixed_content)
                    self._log_event("fix_applied", {
                        "iteration": iteration,
                        "file": target_file,
                        "error": test_output,
                    })
                else:
                    result = {
                        "success": False,
                        "iterations": iteration,
                        "message": "Planner produced no changes",
                        "error": test_output,
                    }
                    self._log_event("agent_complete", result)
                    return result
                    
            except Exception as e:
                result = {
                    "success": False,
                    "iterations": iteration,
                    "message": f"Error applying fix: {str(e)}",
                    "error": test_output,
                }
                self._log_event("agent_complete", result)
                return result
        
        result = {
            "success": False,
            "iterations": self.MAX_ITERATIONS,
            "message": f"Max iterations ({self.MAX_ITERATIONS}) reached",
            "error": test_output if not success else None,
        }
        self._log_event("agent_complete", result)
        return result
    
    def _identify_target_file(self, error_output: str) -> Optional[str]:
        """Identify which file to fix based on error output.
        
        Args:
            error_output: Test error output
            
        Returns:
            Relative path to target file, or None if not identified
        """
        # First, try to find file in error output using allowed_paths
        if self.tools.allowed_paths and len(self.tools.allowed_paths) > 0:
            for allowed_file in self.tools.allowed_paths:
                filename = allowed_file.split("/")[-1]
                if filename in error_output:
                    return allowed_file
        
        # Second, parse pytest output for any .py file
        lines = error_output.split("\n")
        for line in lines:
            if ".py:" in line or ".py " in line:
                for part in line.split():
                    if part.endswith(".py") or ".py:" in part:
                        filepath = part.split(":")[0]
                        if filepath.endswith(".py"):
                            return filepath
        
        # Finally, if we have target_files, return the first one as fallback
        if self.target_files and len(self.target_files) > 0:
            return self.target_files[0]
        
        return None
