# agent-loop

A terminal coding agent CLI with bounded self-correct loop.

## What it is

agent-loop is a simple autonomous coding agent that:

- Runs tests in a loop and attempts to fix failing code
- Operates within a bounded loop (max 8 iterations)
- Stops on test pass, budget exhaustion, or repeated failure
- Maintains an append-only JSONL audit log of all operations
- Enforces security through file and command allowlists
- Supports deterministic planning (default) or optional LLM-based planning

## What it is not

This is **not**:
- Cursor IDE or any Cursor product
- A chat bot or mailbox system
- A GPU job scheduler
- A deployment system

## Installation

Clone the repository and install in development mode:

```bash
git clone https://github.com/RanaPriyansh/agent-loop.git
cd agent-loop
pip install -e ".[dev]"
```

## Usage

Basic usage with deterministic planner (no API key needed):

```bash
agent-loop --test-command "pytest fixtures/broken_code/test_calculator.py" \
           --target-files fixtures/broken_code/calculator.py
```

The agent will:
1. Run the test command
2. If tests fail, identify the problem
3. Generate and apply a fix
4. Repeat until tests pass or max iterations reached
5. Log all operations to `agent_audit.jsonl`

### Command Options

- `--workspace DIR` - Workspace root directory (default: current directory)
- `--test-command CMD` - Test command to run (required, must be allowlisted)
- `--target-files FILE [FILE ...]` - Files the agent can modify
- `--audit-log PATH` - Path for audit log (default: agent_audit.jsonl)
- `--use-llm` - Use LLM planner (requires ANTHROPIC_API_KEY environment variable)

### Allowed Test Commands

For security, only these test commands are allowed:
- `pytest` (and pytest with arguments)
- `cargo test` (and cargo test with arguments)
- `npm test`

### Example: Fixing the Broken Calculator

The repository includes a broken calculator example:

```bash
# The calculator has a bug: add() returns a - b instead of a + b
# The agent will detect this from test failures and fix it

agent-loop --test-command "pytest fixtures/broken_code/test_calculator.py -v" \
           --target-files fixtures/broken_code/calculator.py
```

## Running Tests

Run the test suite (no API key or GPU required):

```bash
pytest
```

All tests use the deterministic planner by default, so they work offline without any external dependencies.

## Security Features

agent-loop implements multiple security layers:

1. **File Allowlist**: Agent can only read/write files explicitly allowed via `--target-files`
2. **Command Allowlist**: Only approved test commands can be executed
3. **Path Traversal Protection**: All file paths are validated to prevent directory escaping
4. **Shell Metacharacter Blocking**: Commands with dangerous characters (`;`, `|`, etc.) are rejected
5. **Audit Log**: Append-only JSONL log records all agent actions

## Architecture

- `agent.py` - Main agent loop coordinator
- `planner.py` - Fix generation (deterministic or LLM-based)
- `tools.py` - Secure file and command operations
- `cli.py` - Command-line interface

## License

MIT License - see LICENSE file for details
