"""CLI entry point for agent-loop."""

import argparse
import sys
from pathlib import Path

from .agent import Agent


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="agent-loop: A terminal coding agent CLI with bounded self-correct loop"
    )
    
    parser.add_argument(
        "--workspace",
        type=str,
        default=".",
        help="Workspace root directory (default: current directory)",
    )
    
    parser.add_argument(
        "--test-command",
        type=str,
        required=True,
        help="Test command to run (must be in allowlist: pytest, cargo test, npm test)",
    )
    
    parser.add_argument(
        "--target-files",
        type=str,
        nargs="*",
        help="Files the agent can modify (relative to workspace root)",
    )
    
    parser.add_argument(
        "--audit-log",
        type=str,
        default="agent_audit.jsonl",
        help="Path for audit log (default: agent_audit.jsonl)",
    )
    
    parser.add_argument(
        "--use-llm",
        action="store_true",
        help="Use LLM planner (requires ANTHROPIC_API_KEY environment variable)",
    )
    
    args = parser.parse_args()
    
    workspace = Path(args.workspace).resolve()
    if not workspace.exists():
        print(f"Error: Workspace directory does not exist: {workspace}", file=sys.stderr)
        sys.exit(1)
    
    try:
        agent = Agent(
            workspace_root=str(workspace),
            test_command=args.test_command,
            target_files=args.target_files,
            audit_log_path=args.audit_log,
            use_llm=args.use_llm,
        )
        
        print(f"Starting agent-loop in {workspace}")
        print(f"Test command: {args.test_command}")
        print(f"Max iterations: {Agent.MAX_ITERATIONS}")
        print()
        
        result = agent.run()
        
        print()
        print("=" * 60)
        print(f"Result: {'SUCCESS' if result['success'] else 'FAILED'}")
        print(f"Iterations: {result['iterations']}")
        print(f"Message: {result['message']}")
        print("=" * 60)
        
        sys.exit(0 if result["success"] else 1)
        
    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
