# CLI Design: agents-pub Command-Line Interface

## Overview

Design document for the `agents-pub` CLI toolkit, orchestrating transcript extraction, persona-based summarization, and HTML page generation for video/content analysis.

---

## 1. Command Structure

### Unified Entry Point
```bash
agents-pub <command> [options]
```

### Top-Level Commands

| Command | Purpose | Phase | Dependencies |
|---------|---------|-------|--------------|
| `extract` | Extract transcripts from sources | 1.3 | subxx, yt-dlp |
| `summarize` | Generate persona-based summaries | 1.3 | OpenRouter API |
| `build` | Generate HTML pages | 1.5 | Jinja2 templates |
| `publish` | Full workflow orchestration | 1.6 | All above |
| `serve` | Local preview server | 1.5 | HTTP server |
| `config` | Configuration management | 1.3 | None |

---

## 2. Command Specifications

### 2.1 `agents-pub extract`

Extract transcripts from video/content sources.

**Syntax:**
```bash
agents-pub extract <url> [options]
agents-pub extract --batch <file>
```

**Arguments:**
- `url` - Source URL (YouTube, blog, etc.)

**Options:**
| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--output, -o` | DIR | `workspace/transcripts/` | Output directory |
| `--format, -f` | STR | auto | Source format (youtube, blog) |
| `--batch` | FILE | - | Process URLs from file |
| `--skip-existing` | FLAG | false | Skip if transcript exists |
| `--adapter` | STR | auto | Force specific adapter |

**Output Files:**
```
workspace/transcripts/<slug>/
  ├── transcript-{hash}.json      # Structured transcript
  ├── transcript-{hash}.md        # Markdown format
  ├── metadata-{hash}.json        # Video metadata
  ├── original-{hash}.srt         # Original subtitles
  └── thumbnail-{hash}.jpg        # Thumbnail image
```

**Exit Codes:**
- `0` - Success
- `1` - Partial failure (batch mode)
- `2` - Complete failure

**Example:**
```bash
# Single extraction
agents-pub extract "https://youtube.com/watch?v=HQQavvdrAA0"

# Batch processing
agents-pub extract --batch urls.txt --skip-existing

# Custom output
agents-pub extract <url> --output ./transcripts/ --format youtube
```

---

### 2.2 `agents-pub summarize`

Generate persona-based summaries from transcripts.

**Syntax:**
```bash
agents-pub summarize <transcript-dir> [options]
agents-pub summarize --batch workspace/transcripts/
```

**Arguments:**
- `transcript-dir` - Directory containing transcript files

**Options:**
| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--personas, -p` | LIST | all | Comma-separated persona IDs |
| `--model, -m` | STR | from .env | OpenRouter model |
| `--output, -o` | FILE | auto | Output path |
| `--batch` | FLAG | false | Process all transcripts |
| `--dry-run` | FLAG | false | Preview without API calls |
| `--retries` | INT | 3 | Max API retry attempts |
| `--timeout` | INT | 60 | API timeout (seconds) |
| `--priority-order` | FLAG | true | Execute by persona priority |

**Output Files:**
```
workspace/transcripts/<slug>/
  └── summaries-{hash}.json       # All persona summaries
```

**Exit Codes:**
- `0` - All summaries generated
- `1` - Some summaries failed
- `2` - All summaries failed

**Example:**
```bash
# Single transcript, all personas
agents-pub summarize workspace/transcripts/video-slug/

# Specific personas
agents-pub summarize workspace/transcripts/video-slug/ \
  --personas developer,architect

# Batch mode with custom model
agents-pub summarize --batch \
  --model anthropic/claude-3-opus \
  --retries 5

# Dry run (preview)
agents-pub summarize workspace/transcripts/video-slug/ --dry-run
```

---

### 2.3 `agents-pub build`

Generate HTML pages from transcripts and summaries.

**Syntax:**
```bash
agents-pub build [options]
```

**Options:**
| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--input, -i` | DIR | `workspace/transcripts/` | Input directory |
| `--output, -o` | DIR | `docs/` | Output directory |
| `--template` | DIR | embedded | Custom template directory |
| `--watch, -w` | FLAG | false | Watch and rebuild on changes |
| `--clean` | FLAG | false | Clean output before build |
| `--index` | FLAG | true | Generate search index |

**Output Structure:**
```
docs/
  ├── index.html                  # Landing page
  ├── browse.html                 # Browse all transcripts
  ├── transcripts/
  │   └── <slug>/
  │       └── index.html          # Individual page
  ├── assets/
  │   ├── css/style.css
  │   ├── js/search.js
  │   ├── js/tabs.js
  │   ├── js/clipboard.js
  │   └── images/
  │       └── thumbnail-{hash}.jpg
  └── data/
      └── index.json              # Search index
```

**Exit Codes:**
- `0` - Build successful
- `1` - Partial failure
- `2` - Build failed

**Example:**
```bash
# Standard build
agents-pub build

# Custom paths
agents-pub build \
  --input ./workspace/transcripts/ \
  --output ./site/

# Watch mode for development
agents-pub build --watch

# Clean build
agents-pub build --clean
```

---

### 2.4 `agents-pub publish`

End-to-end workflow: extract → summarize → build.

**Syntax:**
```bash
agents-pub publish <url> [options]
agents-pub publish --batch <file> [options]
```

**Arguments:**
- `url` - Source URL to process

**Options:**
- Accepts all options from `extract`, `summarize`, `build`
- Additional workflow control:

| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--skip-extract` | FLAG | false | Use existing transcript |
| `--skip-summarize` | FLAG | false | Use existing summaries |
| `--skip-build` | FLAG | false | Skip HTML generation |
| `--serve` | FLAG | false | Start preview server after build |

**Workflow Stages:**
1. **Extract** - Download and parse transcript
2. **Summarize** - Generate persona summaries
3. **Build** - Create HTML pages
4. **Serve** (optional) - Launch preview server

**Example:**
```bash
# Full workflow
agents-pub publish "https://youtube.com/watch?v=..." \
  --personas developer,architect

# Skip extraction (use existing)
agents-pub publish --skip-extract \
  --batch workspace/transcripts/

# Publish and preview
agents-pub publish <url> --serve
```

---

### 2.5 `agents-pub serve`

Local development server for previewing generated pages.

**Syntax:**
```bash
agents-pub serve [options]
```

**Options:**
| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--port, -p` | INT | 8000 | Server port |
| `--host` | STR | localhost | Bind address |
| `--reload` | FLAG | false | Auto-reload on changes |
| `--open` | FLAG | true | Open browser automatically |
| `--docs-dir` | DIR | `docs/` | Directory to serve |

**Example:**
```bash
# Standard preview
agents-pub serve

# Custom port with auto-reload
agents-pub serve --port 3000 --reload

# Serve different directory
agents-pub serve --docs-dir ./site/
```

---

### 2.6 `agents-pub config`

Configuration management and validation.

**Syntax:**
```bash
agents-pub config <subcommand>
```

**Subcommands:**
| Subcommand | Description |
|------------|-------------|
| `show` | Show current configuration |
| `validate` | Validate all config files |
| `init` | Create default .env file |
| `personas` | List available personas |
| `adapters` | List registered adapters |
| `env` | Show environment variables |

**Options:**
| Flag | Type | Description |
|------|------|-------------|
| `--json` | FLAG | Output as JSON |
| `--verbose, -v` | FLAG | Show detailed config |

**Example:**
```bash
# Show all configuration
agents-pub config show

# Validate configs
agents-pub config validate

# List personas with details
agents-pub config personas --verbose

# Initialize .env
agents-pub config init

# JSON output
agents-pub config show --json
```

---

## 3. Configuration Strategy

### 3.1 Configuration Precedence

Priority order (highest to lowest):

1. **CLI Flags** - Command-line arguments
   ```bash
   --model anthropic/claude-3.5-sonnet
   ```

2. **Environment Variables** - .env file
   ```bash
   OPENROUTER_MODEL=anthropic/claude-3.5-sonnet
   ```

3. **Config Files** - pyproject.toml, JSON configs
   ```toml
   [tool.agents-pub]
   default_model = "anthropic/claude-3.5-sonnet"
   ```

4. **Defaults** - Hard-coded defaults in code
   ```python
   DEFAULT_MODEL = "anthropic/claude-3.5-sonnet"
   ```

### 3.2 Configuration Files

#### `.env` (API Keys & Runtime)
```bash
# OpenRouter API
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_MODEL=anthropic/claude-3.5-sonnet
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1

# Behavior
MAX_RETRIES=3
TIMEOUT_SECONDS=60
LOG_LEVEL=INFO
```

#### `data/agents_pub/personas.json` (Personas)
```json
{
  "version": "0.1.0",
  "personas": [...]
}
```

#### `.subxx.toml` (Extraction)
```toml
[output]
directory = "workspace/transcripts"

[format]
naming = "hash"
```

#### `pyproject.toml` (Package Config)
```toml
[tool.agents-pub]
default_model = "anthropic/claude-3.5-sonnet"
workspace_dir = "workspace"
docs_dir = "docs"
```

### 3.3 Validation Rules

**Pre-execution Checks:**
- ✓ API key present (before OpenRouter calls)
- ✓ Persona IDs exist in config
- ✓ Output directories writable
- ✓ Required dependencies installed (yt-dlp, etc.)
- ✓ Valid JSON/TOML syntax in configs
- ✓ Model available on OpenRouter
- ✓ Disk space sufficient for output

**Config Validation:**
```bash
agents-pub config validate
```
Output:
```
✓ .env file found and valid
✓ OpenRouter API key present
✓ Personas config valid (5 personas)
✓ Output directories writable
✓ Dependencies satisfied
⚠ Warning: Model 'custom-model' not verified
```

---

## 4. Execution Pipeline

### 4.1 Service Architecture

```
CLI Commands (Typer)
    ↓
Command Handlers (cli/*.py)
    ↓
Service Layer (services/*.py)
    ↓
Core Modules (personas/, transcript_utils/)
    ↓
External APIs (OpenRouter, yt-dlp)
```

### 4.2 Reusable Services

#### TranscriptService
```python
class TranscriptService:
    """Handles transcript extraction."""
    def extract(url: str, adapter: str = None) -> TranscriptData
    def batch_extract(urls: List[str]) -> List[Result]
```

#### SummaryService
```python
class SummaryService:
    """Handles persona-based summarization."""
    def generate(transcript: TranscriptData, personas: List[str]) -> SummaryCollection
    def batch_generate(transcripts: List[TranscriptData]) -> List[Result]
```

#### BuildService
```python
class BuildService:
    """Handles HTML page generation."""
    def build_all(input_dir: Path, output_dir: Path) -> BuildResult
    def build_one(transcript_dir: Path, output_dir: Path) -> BuildResult
```

### 4.3 Pipeline Orchestration

**Publish Workflow:**
```python
def publish_workflow(url: str, options: Options) -> Result:
    # Stage 1: Extract
    if not options.skip_extract:
        transcript = TranscriptService.extract(url)

    # Stage 2: Summarize
    if not options.skip_summarize:
        summaries = SummaryService.generate(transcript, options.personas)

    # Stage 3: Build
    if not options.skip_build:
        pages = BuildService.build_one(transcript.dir, options.output_dir)

    # Stage 4: Serve (optional)
    if options.serve:
        ServeService.start(options.output_dir)

    return Result(transcript, summaries, pages)
```

---

## 5. Error Handling & Diagnostics

### 5.1 Logging Levels

Global flags:
```bash
--quiet         # Errors only
--verbose, -v   # Info + warnings + errors (default)
--debug         # All logs including API calls
```

**Log Output:**
```
INFO     Starting extraction for https://youtube.com/...
INFO     Found transcript with 34 paragraphs
INFO     Generating summaries for 5 personas...
INFO     [1/5] Developer summary completed (2,341 tokens)
INFO     [2/5] Architect summary completed (1,876 tokens)
WARNING  [3/5] Manager summary retry (timeout)
INFO     [3/5] Manager summary completed (1,542 tokens)
```

### 5.2 Progress Reporting

**Rich Progress Bars:**
```
Extracting transcripts  ████████████████████ 100% 5/5 (0:02:15)
Generating summaries    ████████░░░░░░░░░░░░  40% 2/5 (0:01:30)
Building pages          ████████████████████ 100% 5/5 (0:00:05)
```

**Summary Table:**
```
┌──────────────┬─────────┬─────────┬──────────┐
│ Transcript   │ Extract │ Summary │ Build    │
├──────────────┼─────────┼─────────┼──────────┤
│ video-1      │ ✓       │ ✓       │ ✓        │
│ video-2      │ ✓       │ ✓ (4/5) │ ✓        │
│ video-3      │ ✗       │ -       │ -        │
└──────────────┴─────────┴─────────┴──────────┘

Summary: 2/3 complete, 1 failed
```

### 5.3 Failure Behaviors

#### API Failures
**Strategy:**
- Retry with exponential backoff (3 attempts default)
- Wait times: 1s, 2s, 4s
- Log each attempt
- Continue with other personas on persistent failure

**Example:**
```
WARNING  API call failed (timeout), retrying (1/3)...
WARNING  API call failed (timeout), retrying (2/3)...
ERROR    API call failed after 3 attempts, skipping persona 'manager'
INFO     Continuing with remaining personas...
```

#### Batch Processing
**Behavior:**
- Collect errors, don't stop on first failure
- Report all errors at end
- Save partial results
- Exit code indicates severity

**Error Collection:**
```python
results = []
errors = []

for url in urls:
    try:
        result = process(url)
        results.append(result)
    except Exception as e:
        errors.append((url, e))

# Report at end
if errors:
    console.print("\n[red]Failed items:[/red]")
    for url, error in errors:
        console.print(f"  {url}: {error}")
```

#### Graceful Degradation
| Missing Component | Behavior |
|-------------------|----------|
| Summaries | Generate HTML with transcript only |
| Metadata | Use filename/URL fallbacks |
| Templates | Use embedded defaults |
| Thumbnails | Use placeholder image |

### 5.4 Exit Codes

| Code | Meaning | Example |
|------|---------|---------|
| 0 | Complete success | All operations succeeded |
| 1 | Partial failure | Some items failed in batch |
| 2 | Complete failure | All operations failed |
| 3 | Config error | Invalid configuration |
| 4 | API error | API key invalid/missing |

---

## 6. Output Contract

### 6.1 Directory Layout

```
project/
├── workspace/                    # Working directory (git-ignored)
│   ├── transcripts/
│   │   └── <video-slug>/
│   │       ├── transcript-{hash}.json
│   │       ├── transcript-{hash}.md
│   │       ├── metadata-{hash}.json
│   │       ├── original-{hash}.srt
│   │       ├── thumbnail-{hash}.jpg
│   │       └── summaries-{hash}.json
│   ├── drafts/                  # WIP content
│   └── temp/                    # Temp files
│
├── docs/                        # Published site (git-tracked)
│   ├── index.html
│   ├── browse.html
│   ├── transcripts/
│   │   └── <video-slug>/
│   │       └── index.html
│   ├── assets/
│   │   ├── css/
│   │   ├── js/
│   │   └── images/
│   └── data/
│       └── index.json
│
├── data/                        # Configuration (git-tracked)
│   └── agents_pub/
│       ├── personas.json
│       └── persona_schema.json
│
└── .env                         # Secrets (git-ignored)
```

### 6.2 File Naming Convention

**Pattern:** `{type}-{hash}.{ext}`

**Hash Generation:**
```python
hash = hashlib.sha256(video_id.encode()).hexdigest()[:8]
# Example: "7f6232a7" from video ID "HQQavvdrAA0"
```

**Deterministic & Collision-Resistant:**
- Same video ID → same hash
- Different videos → different hashes (virtually guaranteed)
- 8 characters = 4 billion combinations

### 6.3 Stdout vs Files

**Stdout:**
- Progress indicators
- Log messages
- Summary tables
- JSON output (with `--json` flag)

**Files:**
- Transcript data (JSON, Markdown)
- Summaries (JSON)
- HTML pages
- Assets (CSS, JS, images)

**Machine-Readable Output:**
```bash
agents-pub extract <url> --json
```
Output:
```json
{
  "success": true,
  "transcript_path": "workspace/transcripts/video-slug/transcript-7f6232a7.json",
  "hash": "7f6232a7",
  "metadata": {...}
}
```

---

## 7. Integration Hooks

### 7.1 Custom Adapters

**Plugin Architecture:**
```python
# my_adapters.py
from agents_pub import TranscriptAdapter, register_adapter

class BlogAdapter(TranscriptAdapter):
    def can_handle(self, transcript):
        return "blog_content" in transcript

    def to_llm_string(self, transcript, **kwargs):
        return transcript["blog_content"]

# Register before CLI runs
register_adapter(BlogAdapter(), priority=0)
```

**CLI Usage:**
```bash
# Auto-detects blog adapter
agents-pub extract https://blog.example.com/post

# Force specific adapter
agents-pub extract <url> --adapter blog
```

### 7.2 Custom Personas

**JSON Extension:**
```json
{
  "version": "0.1.0",
  "personas": [
    {
      "id": "security_expert",
      "name": "Security Expert",
      "inherit_from": "developer",
      "summarization": {
        "focus_areas": ["security", "vulnerabilities", "best practices"]
      }
    }
  ]
}
```

**CLI Usage:**
```bash
# Use custom persona
agents-pub summarize workspace/transcripts/video-slug/ \
  --personas security_expert,developer
```

### 7.3 Template Customization

**Directory Structure:**
```
custom-templates/
├── transcript.html       # Individual page
├── index.html           # Landing page
├── browse.html          # Browse page
└── partials/
    ├── header.html
    └── footer.html
```

**CLI Usage:**
```bash
agents-pub build --template ./custom-templates/
```

**Jinja2 Variables:**
```jinja2
{{ video_title }}
{{ video_url }}
{{ personas }}  {# List of PersonaSummary #}
{{ transcript_html }}
{{ citation }}
```

### 7.4 Entry Points (pyproject.toml)

```toml
[project.scripts]
agents-pub = "agents_pub.cli:app"

[project.entry-points."agents_pub.adapters"]
youtube = "agents_pub.transcript_utils:YouTubeTranscriptAdapter"

[project.entry-points."agents_pub.templates"]
default = "agents_pub.templates:get_default_templates"
```

**Benefits:**
- Plugin discovery
- Third-party extensions
- No core code modification needed

---

## 8. Implementation Plan

### Phase 1: CLI Foundation (Week 1)
**Deliverables:**
- [ ] `src/agents_pub/cli/__init__.py` - Main Typer app
- [ ] `src/agents_pub/cli/config.py` - Config command
- [ ] `src/agents_pub/cli/utils.py` - Shared utilities
- [ ] Environment validation
- [ ] Logging setup (Rich integration)
- [ ] Error handling framework

**Dependencies:** typer, rich, python-dotenv

### Phase 2: Extract Command (Week 1-2)
**Deliverables:**
- [ ] `src/agents_pub/cli/extract.py` - Extract command
- [ ] `src/agents_pub/services/transcript_service.py` - Service layer
- [ ] Integration with subxx
- [ ] Batch processing
- [ ] Skip-existing logic
- [ ] Progress reporting

**Dependencies:** subxx (git submodule), yt-dlp

### Phase 3: Summarize Command (Week 2)
**Deliverables:**
- [ ] `src/agents_pub/cli/summarize.py` - Summarize command
- [ ] `src/agents_pub/personas/generator.py` - LLM integration
- [ ] `src/agents_pub/services/summary_service.py` - Service layer
- [ ] OpenRouter API client
- [ ] Retry logic with exponential backoff
- [ ] Batch mode support
- [ ] Dry-run mode

**Dependencies:** openai (for OpenRouter), python-dotenv

### Phase 4: Build Command (Week 2-3)
**Deliverables:**
- [ ] `src/agents_pub/cli/build.py` - Build command
- [ ] `src/agents_pub/services/build_service.py` - Service layer
- [ ] `src/agents_pub/templates/` - Jinja2 templates
- [ ] HTML page generation
- [ ] Search index generation
- [ ] Watch mode (file watcher)
- [ ] Asset copying

**Dependencies:** jinja2, markdown, watchdog (for watch mode)

### Phase 5: Publish & Serve (Week 3)
**Deliverables:**
- [ ] `src/agents_pub/cli/publish.py` - Workflow orchestration
- [ ] `src/agents_pub/cli/serve.py` - Preview server
- [ ] Pipeline coordination
- [ ] HTTP server (simple)
- [ ] Auto-reload support

**Dependencies:** http.server (stdlib)

### Phase 6: Polish & Documentation (Week 3-4)
**Deliverables:**
- [ ] Comprehensive CLI help text
- [ ] Usage examples
- [ ] Error message improvements
- [ ] Performance optimization
- [ ] Integration tests
- [ ] CI/CD workflow updates
- [ ] User documentation

---

## 9. Testing Strategy

### Unit Tests
```python
# tests/cli/test_extract.py
def test_extract_command_single_url():
    result = runner.invoke(app, ["extract", "https://youtube.com/..."])
    assert result.exit_code == 0

def test_extract_command_batch_mode():
    ...

# tests/services/test_transcript_service.py
def test_transcript_service_extract():
    service = TranscriptService()
    result = service.extract("https://youtube.com/...")
    assert result.success
```

### Integration Tests
```python
# tests/integration/test_publish_workflow.py
def test_full_publish_workflow(tmp_path):
    # End-to-end test
    result = runner.invoke(app, [
        "publish",
        "https://youtube.com/...",
        "--output", str(tmp_path),
        "--personas", "developer"
    ])
    assert result.exit_code == 0
    assert (tmp_path / "docs" / "index.html").exists()
```

### CLI Tests
```python
from typer.testing import CliRunner

runner = CliRunner()

def test_config_show():
    result = runner.invoke(app, ["config", "show"])
    assert "OpenRouter" in result.stdout
```

---

## 10. Examples & Use Cases

### Example 1: Quick Start
```bash
# 1. Initialize config
agents-pub config init

# 2. Edit .env (add API key)
# OPENROUTER_API_KEY=sk-or-v1-...

# 3. Process single video
agents-pub publish "https://youtube.com/watch?v=HQQavvdrAA0"

# 4. Preview
agents-pub serve
```

### Example 2: Batch Processing
```bash
# Create URL list
cat > urls.txt <<EOF
https://youtube.com/watch?v=video1
https://youtube.com/watch?v=video2
https://youtube.com/watch?v=video3
EOF

# Process all
agents-pub publish --batch urls.txt

# Check results
agents-pub config show
```

### Example 3: Custom Workflow
```bash
# Extract only
agents-pub extract "https://youtube.com/..." --output ./data/

# Summarize with specific personas
agents-pub summarize ./data/video-slug/ \
  --personas developer,security_expert \
  --model anthropic/claude-3-opus

# Build with custom templates
agents-pub build \
  --input ./data/ \
  --output ./site/ \
  --template ./my-templates/

# Serve on custom port
agents-pub serve --port 3000 --docs-dir ./site/
```

### Example 4: Development Workflow
```bash
# Watch mode for template development
agents-pub build --watch &

# Serve with auto-reload
agents-pub serve --reload --port 8080
```

### Example 5: CI/CD Pipeline
```bash
#!/bin/bash
# .github/workflows/publish.sh

set -e

# Validate config
agents-pub config validate

# Extract new videos (from list)
agents-pub extract --batch new-videos.txt --skip-existing

# Generate summaries (all transcripts)
agents-pub summarize --batch --retries 5

# Build site
agents-pub build --clean

# Deploy (external tool)
netlify deploy --dir=docs --prod
```

---

## 11. Future Enhancements

### Planned Features
- [ ] Webhook support for CI/CD triggers
- [ ] Incremental builds (only changed content)
- [ ] Multi-language support
- [ ] Video timestamp deep-linking
- [ ] RSS feed generation
- [ ] Analytics integration
- [ ] Custom summary templates
- [ ] Batch status dashboard (web UI)

### Plugin System
- [ ] Adapter plugin architecture
- [ ] Persona plugin system
- [ ] Template marketplace
- [ ] Custom export formats (PDF, EPUB)

---

## Appendix A: CLI Help Output

```
$ agents-pub --help

Usage: agents-pub [OPTIONS] COMMAND [ARGS]...

  agents-pub: Video transcript analysis and persona-based summarization.

Commands:
  extract     Extract transcripts from video sources
  summarize   Generate persona-based summaries
  build       Generate HTML pages from transcripts
  publish     Full workflow: extract → summarize → build
  serve       Preview generated pages locally
  config      Configuration management

Options:
  --version   Show version and exit
  --help      Show this message and exit

Run 'agents-pub COMMAND --help' for command-specific help.
```

---

## Appendix B: Configuration Examples

### Complete .env File
```bash
# OpenRouter API Configuration
OPENROUTER_API_KEY=sk-or-v1-abcd1234...
OPENROUTER_MODEL=anthropic/claude-3.5-sonnet
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_SITE_URL=https://your-site.com
OPENROUTER_SITE_NAME=agents-pub

# Behavior Configuration
MAX_RETRIES=3
TIMEOUT_SECONDS=60
LOG_LEVEL=INFO
PROGRESS_BAR=true

# Directory Configuration
WORKSPACE_DIR=workspace
DOCS_DIR=docs
TRANSCRIPT_DIR=workspace/transcripts

# Build Configuration
WATCH_ENABLED=false
CLEAN_BUILD=false
GENERATE_INDEX=true
```

### pyproject.toml Configuration
```toml
[tool.agents-pub]
default_model = "anthropic/claude-3.5-sonnet"
workspace_dir = "workspace"
docs_dir = "docs"
default_personas = ["developer", "architect"]

[tool.agents-pub.extract]
skip_existing = true
format = "auto"

[tool.agents-pub.summarize]
retries = 3
timeout = 60
priority_order = true

[tool.agents-pub.build]
clean = false
watch = false
generate_index = true
```
