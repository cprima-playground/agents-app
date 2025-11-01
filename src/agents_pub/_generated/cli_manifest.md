# agents-pub commands
- agents-pub summarize: Generate persona-based summaries from transcripts
  - agents-pub summarize generate: Generate persona-based summaries from a transcript.

Uses OpenRouter API to generate summaries tailored to different personas
(Developer, Architect, Manager, etc.) using a two-pass hierarchical approach.

Example:
    agents-pub summarize transcript.json
    agents-pub summarize transcript.json --persona developer --persona architect
  - agents-pub summarize validate: Validate existing summaries for quality.

Runs validation checks: length, structure, grounding, citations.

Example:
    agents-pub summarize validate summaries.json --transcript transcript.json
- agents-pub build: Generate HTML pages from summaries
  - agents-pub build pages: Generate HTML pages from summary data.

Creates publication-ready HTML with:
- Embedded video player
- Tabbed persona summaries
- Full transcript view
- Citation and metadata

Example:
    agents-pub build pages summaries.json
    agents-pub build pages summaries.json --output custom-docs/
  - agents-pub build index: Generate search index from built pages.

Creates searchable index of all transcripts and summaries.

Example:
    agents-pub build index
    agents-pub build index docs/ --output custom-index.json
- agents-pub publish: Full publication workflow orchestration
  - agents-pub publish workflow: Run the complete publication workflow.

Executes the full pipeline:
1. Extract transcript from source
2. Generate persona summaries
3. Build HTML pages
4. Update search index

Supports partial workflow with --skip-* flags for iterative development.

Example:
    agents-pub publish https://www.youtube.com/watch?v=VIDEO_ID
    agents-pub publish transcript.json --skip-extract
    agents-pub publish source --dry-run
  - agents-pub publish batch: Run publication workflow for multiple sources.

Process multiple videos in batch mode with optional parallelization.

Example:
    agents-pub publish batch sources.txt
    agents-pub publish batch sources.txt --parallel 3
- agents-pub serve: Local preview server for development
  - agents-pub serve start: Start local HTTP server for preview.

Serves the docs/ directory for local development and preview.
Optionally watches for file changes and reloads automatically.

Example:
    agents-pub serve
    agents-pub serve --port 3000 --reload
    agents-pub serve docs/ --no-open
- agents-pub config: Configuration validation and management
  - agents-pub config validate: Validate persona configuration.

Checks persona configuration for:
- JSON Schema compliance
- Required fields
- Inheritance chains
- Circular references

Example:
    agents-pub config validate
    agents-pub config validate --config custom-personas.json
  - agents-pub config show: Show current configuration.

Displays loaded persona configurations with their settings.

Example:
    agents-pub config show
    agents-pub config show --all
  - agents-pub config personas: List available personas.

Shows all available persona IDs, names, and enabled status.

Example:
    agents-pub config personas
  - agents-pub config check: Check environment and dependencies.

Verifies:
- Required environment variables (OPENROUTER_API_KEY)
- Python version
- Package dependencies
- Configuration file accessibility

Example:
    agents-pub config check