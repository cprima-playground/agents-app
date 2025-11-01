# CLI Design: agents-pub Command-Line Interface

## Overview

Command-line interface for generating persona-based summaries from video transcripts and building publication-ready HTML pages.

**Current Scope:** Summarization and static site generation only. Transcript extraction is handled externally (e.g., via `subxx` or other tools).

---

## 1. Command Structure

### Unified Entry Point
```bash
agents-pub <command> [options]
```

### Available Commands

| Command | Purpose | Status |
|---------|---------|--------|
| `summarize` | Generate persona-based summaries from transcripts | ✅ Implemented |
| `build` | Generate HTML pages from summaries | ✅ Implemented |
| `config` | Configuration management and validation | ✅ Implemented |

### Out of Scope
- ~~`extract`~~ - Use external tools (subxx, yt-dlp)
- ~~`publish`~~ - Removed (use individual commands)
- ~~`serve`~~ - Removed (use standard HTTP server)

---

## 2. Command Specifications

### 2.1 `agents-pub summarize`

Generate persona-based summaries from transcript files.

**Syntax:**
```bash
agents-pub summarize generate <transcript-file> [options]
```

**Arguments:**
- `transcript-file` - Path to transcript JSON file

**Options:**
| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--personas, -p` | LIST | all | Comma-separated persona IDs |
| `--output, -o` | FILE | auto | Output path for summaries JSON |
| `--model` | STR | from .env | OpenRouter model override |
| `--max-tokens` | INT | 2000 | Max tokens per summary |
| `--temperature` | FLOAT | 0.3 | LLM temperature |

**Output:**
```json
{
  "video_id": "HQQavvdrAA0",
  "video_title": "MCP and Java Apps",
  "personas": [
    {
      "persona_id": "developer",
      "persona_name": "Developer",
      "summary": "...",
      "token_count": 1234
    }
  ],
  "model_used": "anthropic/claude-3.5-sonnet",
  "generated_at": "2025-11-01T12:00:00Z"
}
```

**Example:**
```bash
# All personas
agents-pub summarize generate workspace/transcripts/video-slug/transcript.json

# Specific personas
agents-pub summarize generate transcript.json \
  --personas developer,architect \
  --output summaries.json

# Custom model
agents-pub summarize generate transcript.json \
  --model anthropic/claude-3-opus
```

---

### 2.2 `agents-pub build`

Generate HTML pages from transcript summaries.

**Syntax:**
```bash
agents-pub build pages [options]
```

**Options:**
| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--input, -i` | DIR | `workspace/transcripts/` | Input directory |
| `--output, -o` | DIR | `docs/` | Output directory |
| `--template` | DIR | embedded | Custom template directory |

**Output Structure:**
```
docs/
  ├── index.html                  # Landing page
  ├── transcripts/
  │   └── <slug>/
  │       └── index.html          # Individual page
  └── assets/
      ├── css/style.css
      └── js/tabs.js
```

**Example:**
```bash
# Standard build
agents-pub build pages

# Custom paths
agents-pub build pages \
  --input ./workspace/ \
  --output ./site/
```

---

### 2.3 `agents-pub config`

Configuration management and validation.

**Syntax:**
```bash
agents-pub config <subcommand>
```

**Subcommands:**
| Subcommand | Description | Status |
|------------|-------------|--------|
| `validate` | Validate configuration files | ✅ Implemented |
| `show` | Show current configuration | 🚧 Planned |
| `personas` | List available personas | 🚧 Planned |

**Example:**
```bash
# Validate all configs
agents-pub config validate

# Show configuration (planned)
agents-pub config show

# List personas (planned)
agents-pub config personas
```

---

## 3. Configuration

### 3.1 Configuration Files

#### `.env` - API Keys & Runtime
```bash
# OpenRouter API
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_MODEL=anthropic/claude-3.5-sonnet
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_SITE_URL=https://your-site.com
OPENROUTER_SITE_NAME=agents-pub

# Optional: separate test API key
OPENROUTER_TEST_API_KEY=sk-or-test-...
```

#### `.openrouter.toml` - Operational Tuning (Optional)
```toml
[retry]
max_retries = 5
base_delay = 2.0
max_delay = 120.0

[connection]
timeout = 90.0
```

#### `data/agents_pub/personas.json` - Persona Definitions
```json
{
  "version": "0.1.0",
  "personas": [
    {
      "id": "developer",
      "name": "Developer",
      "enabled": true,
      "priority": 1,
      "summarization": {
        "approach": "extractive",
        "focus_areas": ["code examples", "technical implementation"]
      }
    }
  ]
}
```

### 3.2 Configuration Precedence

1. **CLI Flags** - Command-line arguments (highest)
2. **Environment Variables** - .env file
3. **TOML Config** - .openrouter.toml
4. **Defaults** - Hard-coded defaults (lowest)

---

## 4. Workflow Examples

### Example 1: Basic Workflow
```bash
# 1. Extract transcript (external tool)
subxx <url> --output workspace/transcripts/

# 2. Generate summaries
agents-pub summarize generate \
  workspace/transcripts/video-slug/transcript.json

# 3. Build HTML pages
agents-pub build pages

# 4. Preview (use any HTTP server)
python -m http.server --directory docs/ 8000
```

### Example 2: Custom Personas
```bash
# Only specific personas
agents-pub summarize generate transcript.json \
  --personas developer,architect \
  --output custom-summaries.json

# Build from custom summaries
agents-pub build pages --input ./
```

### Example 3: Development Mode
```bash
# Generate with verbose logging
agents-pub -v summarize generate transcript.json

# Validate configuration first
agents-pub config validate

# Build with custom templates
agents-pub build pages --template ./my-templates/
```

---

## 5. Testing

### Running Tests
```bash
# All tests
pytest

# With coverage
pytest --cov=agents_pub

# Live OpenRouter smoke test (requires API key)
pytest --run-openrouter-smoke -v
```

### Test Structure
```
src/agents_pub/tests/
├── conftest.py                    # Pytest config (loads .env)
├── llm/
│   ├── test_provider.py           # LLM provider unit tests
│   └── test_openrouter_live.py    # Live API integration test
├── test_generator.py              # Summary generation tests
├── test_loader_improvements.py    # Persona loader tests
└── test_cli_smoke.py              # CLI smoke tests
```

---

## 6. Architecture

### 6.1 Module Structure
```
src/agents_pub/
├── cli/                           # Command-line interface
│   ├── __init__.py                # Main Typer app
│   └── commands/
│       ├── summarize.py           # Summarize command
│       ├── build.py               # Build command
│       └── config.py              # Config command
│
├── llm/                           # LLM provider abstraction
│   ├── __init__.py
│   └── provider.py                # Protocol-based provider
│
├── personas/                      # Persona system
│   ├── models.py                  # Data models
│   ├── loader.py                  # Config loader
│   ├── generator.py               # Summary generator
│   └── validator.py               # Quality validation
│
└── transcript_utils.py            # Transcript adapters
```

### 6.2 Key Design Patterns

**Protocol-Based LLM Provider**
- Uses `typing.Protocol` for loose coupling
- Supports any LLM provider implementing the interface
- Easy mocking for tests

**Persona Configuration**
- JSON-based configuration with inheritance
- Priority-based execution order
- Extensible quality controls

**Adapter Pattern**
- Pluggable transcript adapters
- YouTube, generic formats supported
- Register custom adapters at runtime

---

## 7. Current Limitations & Future Work

### Current Limitations
- No built-in transcript extraction (use external tools)
- No batch processing (process one file at a time)
- No incremental builds
- No built-in preview server

### Future Enhancements (Low Priority)
- [ ] Batch mode for summarize command
- [ ] Watch mode for build command
- [ ] `config show` subcommand
- [ ] `config personas` subcommand
- [ ] Progress bars for long operations
- [ ] Retry progress tracking

---

## 8. Dependencies

**Core:**
- `click>=8.0` - CLI framework foundation
- `typer` - High-level CLI builder
- `rich` - Terminal formatting
- `requests>=2.32.5` - HTTP client for OpenRouter

**Optional:**
- `python-dotenv` - .env file loading (dev dependency)
- `tomli>=2.0.0` - TOML parsing for Python <3.11

**Testing:**
- `pytest>=7.0`
- `pytest-cov` - Coverage reporting

---

## Appendix: CLI Help Output

```
$ agents-pub --help

Usage: agents-pub [OPTIONS] COMMAND [ARGS]...

  agents-pub: Generate persona-based content summaries.

  This tool generates persona-specific summaries from video transcripts
  using LLMs and builds publication-ready HTML pages.

Commands:
  summarize   Generate persona-based summaries from transcripts
  build       Generate HTML pages from summaries
  config      Configuration management and validation

Options:
  --verbose, -v       Enable verbose logging
  --config, -c PATH   Path to configuration file
  --output-dir, -o    Override default output directory
  --version           Show version and exit
  --help              Show this message and exit
```

---

## Document Status

**Last Updated:** 2025-11-01
**Status:** ✅ Current (reflects implemented scope)
**Next Review:** After build command implementation
