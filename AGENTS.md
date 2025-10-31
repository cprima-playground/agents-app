# Repository Guidelines

## Project Structure & Module Organization
The Python package lives in `src/agents_pub`, with transcript adapters under `transcript_utils/` and their unit tests in `src/agents_pub/tests`. Customer-facing templates and documentation sit in `templates/` and `docs/`. Operational data is split between `workspace/` (draft inputs, temporary transcripts) and `editorial/` (curated assets and published deliverables). The `vendor/cprima/subxx-gist` submodule provides the subtitle toolkit; update it with `git submodule update --init --remote` when downstream changes land.

## Build, Test, and Development Commands
Install runtime dependencies with `uv pip install -e .` and add developer tooling via `uv pip install -e ".[dev]"`. Run the adapter test suite using `uv run pytest`, or add coverage details with `uv run pytest --cov=src/agents_pub --cov-report=term-missing`. The editorial workflow scripts are executed through the vendor CLI, for example `uv run python vendor/cprima/subxx-gist/__main__.py subs <url> --md --output-dir workspace/transcripts`. Use `uv lock` after dependency bumps so CI picks up the new `uv.lock`.

## Coding Style & Naming Conventions
Follow PEP 8 with four-space indentation, descriptive snake_case function names, and UpperCamelCase classes. Type hints are mandatory for public functions, and module docstrings should summarize intent and context, mirroring the existing adapter modules. Keep line length under 100 characters unless readability suffers. When adding utilities, expose the public surface in `src/agents_pub/__init__.py` so downstream agents inherit the API consistently.

## Testing Guidelines
Place new tests under `src/agents_pub/tests`, mirroring the module under test (e.g., `test_<module>.py`). Prefer pytest parametrization for adapter edge cases and construct fixtures that read from `workspace/` samples rather than remote URLs. Maintain or improve coverage for changed files; invoke `uv run pytest --maxfail=1` before opening a PR to catch regressions early.

## Commit & Pull Request Guidelines
Commits follow the `<type>: <imperative summary>` pattern seen in history (`feat:`, `docs:`, `setup:`). Squash incidental fixups locally so each commit narrates one logical change. Pull requests should describe the workflow impact, list manual test commands, link to tracking issues, and attach transcript snippets or screenshots when UI output changes so editorial reviewers can verify context quickly.

## Security & Configuration Tips
Copy `.env.example` to `.env` for local secrets, and never commit real API keys. Adjust `.subxx.toml` defaults instead of hardcoding paths, and review new dependencies for license compatibility before updating `pyproject.toml`.
