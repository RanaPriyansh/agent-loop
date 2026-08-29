# agent-loop

Terminal coding agent with bounded self-correct loop.

## Install

```bash
pip install -e ".[dev]"
```

## Usage

```bash
agent-loop --test-command "pytest fixtures/broken_code/test_calculator.py" \
           --target-files fixtures/broken_code/calculator.py
```

Runs tests in a loop, applies fixes, stops on pass or max iterations (8). Logs to `agent_audit.jsonl`.

Options:
- `--workspace DIR` - workspace root
- `--test-command CMD` - test command (allowlisted: pytest, cargo test, npm test)
- `--target-files FILE [...]` - files agent can modify
- `--audit-log PATH` - audit log path
- `--use-llm` - use LLM planner (requires ANTHROPIC_API_KEY)

## Test

```bash
pytest
```

## Fixtures

Two broken fixtures for testing:
- `fixtures/broken_code/calculator.py` - arithmetic with bug
- `fixtures/broken_code/string_reverser.py` - string ops with bug

## Security

File allowlist, command allowlist, path traversal protection, shell metacharacter blocking, append-only audit log.

## License

MIT
