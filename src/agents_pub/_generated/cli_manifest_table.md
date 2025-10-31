Command | Type | Details
--- | --- | ---
`agents-pub` | group | Generate and publish persona-based content summaries from video transcripts.
`agents-pub` | option | **--verbose, -v** — Enable verbose logging
`agents-pub` | option | **--config, -c** — Path to configuration file
`agents-pub` | option | **--output-dir, -o** — Override default output directory
`agents-pub` | option | **--version** — Show version and exit
`agents-pub summarize` | group | Generate persona-based summaries from transcripts
`agents-pub summarize generate` | command | Generate persona-based summaries from a transcript.
`agents-pub summarize generate` | option | **transcript** — Path to transcript JSON file
`agents-pub summarize generate` | option | **--persona, -p** — Specific personas to generate (default: all enabled)
`agents-pub summarize generate` | option | **--output, -o** — Output file path (default: workspace/summaries/summaries-{hash}.json)
`agents-pub summarize generate` | option | **--validate, --no-validate** — Run quality validation on generated summaries
`agents-pub summarize validate` | command | Validate existing summaries for quality.
`agents-pub summarize validate` | option | **summary_file** — Path to summaries JSON file
`agents-pub summarize validate` | option | **--transcript, -t** — Original transcript for grounding validation
`agents-pub build` | group | Generate HTML pages from summaries
`agents-pub build pages` | command | Generate HTML pages from summary data.
`agents-pub build pages` | option | **summary_file** — Path to summaries JSON file
`agents-pub build pages` | option | **--output, -o** — Output directory (default: docs/)
`agents-pub build pages` | option | **--templates, -t** — Custom template directory
`agents-pub build index` | command | Generate search index from built pages.
`agents-pub build index` | option | **docs_dir** — Documentation directory to index
`agents-pub build index` | option | **--output, -o** — Output index file (default: docs/data/index.json)
`agents-pub publish` | group | Full publication workflow orchestration
`agents-pub publish workflow` | command | Run the complete publication workflow.
`agents-pub publish workflow` | option | **source** — Video URL or transcript file
`agents-pub publish workflow` | option | **--skip-extract** — Skip extraction (use existing transcript)
`agents-pub publish workflow` | option | **--skip-summarize** — Skip summarization (use existing summaries)
`agents-pub publish workflow` | option | **--skip-build** — Skip HTML building
`agents-pub publish workflow` | option | **--dry-run** — Show what would be done without executing
`agents-pub publish batch` | command | Run publication workflow for multiple sources.
`agents-pub publish batch` | option | **sources_file** — File containing list of sources (one per line)
`agents-pub publish batch` | option | **--parallel, -p** — Number of parallel workflows
`agents-pub serve` | group | Local preview server for development
`agents-pub serve start` | command | Start local HTTP server for preview.
`agents-pub serve start` | option | **docs_dir** — Documentation directory to serve
`agents-pub serve start` | option | **--port, -p** — Port to serve on
`agents-pub serve start` | option | **--host, -h** — Host to bind to
`agents-pub serve start` | option | **--open, --no-open** — Open browser automatically
`agents-pub serve start` | option | **--reload** — Enable live reload on file changes
`agents-pub config` | group | Configuration validation and management
`agents-pub config validate` | command | Validate persona configuration.
`agents-pub config validate` | option | **--config, -c** — Persona config file to validate (default: bundled)
`agents-pub config validate` | option | **--schema, --no-schema** — Validate against JSON Schema
`agents-pub config show` | command | Show current configuration.
`agents-pub config show` | option | **--all, -a** — Show all personas including disabled
`agents-pub config personas` | command | List available personas.
`agents-pub config check` | command | Check environment and dependencies.