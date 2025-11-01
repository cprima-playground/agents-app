# Development Plan: Phase 1 - Multi-Persona Content Generation


## Todo List

### Phase 1.1: Foundation & Configuration
- [x] Add OpenRouter integration to pyproject.toml
- [x] Create .env.example with OPENROUTER_API_KEY
- [x] Create persona configuration system under src/agents_pub/personas/
- [x] Define default persona profiles (Developer, Architect, Manager, Writer, Learner)
- [x] Create persona configuration schema (JSON) in data/agents_pub

### Phase 1.2: Persona Package Development
- [x] Create src/agents_pub/personas/__init__.py
- [x] Create src/agents_pub/personas/models.py (data classes)
- [x] Create src/agents_pub/personas/loader.py (load persona configs)
  - [x] Portable path resolution using importlib.resources
  - [x] JSON Schema validation (fail-fast on malformed configs)
  - [x] Persona inheritance resolution with deep merge
- [x] Create src/agents_pub/personas/generator.py (LLM summary generation)
- [x] Create src/agents_pub/personas/validator.py (quality controls)
- [x] Add comprehensive tests (122 total tests passing, 1 skipped)
- [x] Move persona data to src/agents_pub/data/ for package bundling
- [x] Persona configurations in data/agents_pub/personas.json (JSON format)

### Phase 1.3: Summary Generation Pipeline
- [x] Implement OpenRouter API client (src/agents_pub/llm/provider.py - Protocol-based)
- [x] Parse transcript JSON from subxx output (via transcript_utils)
- [x] Generate summaries for each configured persona (two-pass approach)
- [x] Add error handling and retry logic (exponential backoff with TOML config)
- [x] Implement quality validation system (validator.py)
- [x] Create CLI command: `agents-pub summarize generate`
- [x] Output unified summaries JSON file: summaries.json

### Phase 1.4: GitHub Pages Structure
- [ ] Create docs/ directory structure
- [ ] Create docs/index.html (landing page with search)
- [ ] Create docs/browse.html (browse all transcripts)
- [ ] Create docs/css/style.css
- [ ] Create docs/js/search.js
- [ ] Create docs/js/clipboard.js
- [ ] Create docs/js/tabs.js (persona tab switching)
- [ ] Create docs/templates/transcript.html (Jinja2 template)

### Phase 1.5: Page Generation
- [ ] Create tools/build_pages.py
- [ ] Read transcript data from workspace/transcripts/
- [ ] Read summaries from summaries-{hash}.json
- [ ] Generate HTML pages with embedded video, tabbed summaries, transcript, citation
- [ ] Copy thumbnails to docs/assets/images/
- [ ] Generate searchable index: docs/data/index.json

### Phase 1.6: Workflow Automation
- [ ] Create tools/publish_workflow.py
- [ ] Update .github/workflows/build-preview.yml
- [ ] Configure GitHub Pages deployment
- [ ] Test end-to-end workflow
- [ ] Document usage in README

### Phase 1.7: Taxonomy & Tag Generation
- [ ] Define corporate taxonomy in src/agents_pub/taxonomy/
- [ ] Create taxonomy.yaml with hierarchical categories
- [ ] Implement LLM-based tag suggestion
- [ ] Add tag confidence scores to summaries JSON
- [ ] Include suggested tags in HTML pages

---

## LLM Implementation Strategy

### Overview

The LLM system generates persona-specific summaries from video transcripts using a **hierarchical refinement pattern** to ensure quality, consistency, and grounded outputs.

### Supported Personas

1. **Developer** 💻
   - Focus: Code examples, implementation steps, technical details
   - Output: Step-by-step how-to with code blocks
   - Length: ~1000 tokens
   - Style: Practical, hands-on

2. **Architect** 🏗️
   - Focus: System design, patterns, component interactions
   - Output: Architecture overview with design rationale
   - Length: ~800 tokens
   - Style: Strategic, high-level

3. **Manager** 📊
   - Focus: Business value, outcomes, resource planning
   - Output: Executive summary with ROI
   - Length: ~600 tokens
   - Style: Non-technical, business-focused

4. **Technical Writer** 📝
   - Focus: Documentation structure, terminology, user flows
   - Output: Documentation outline with key terms
   - Length: ~800 tokens
   - Style: Structured, clear

5. **Learner** 🎓
   - Focus: Foundational concepts, learning path, explanations
   - Output: Educational guide building from basics
   - Length: ~700 tokens
   - Style: Simple, progressive

---

### Prompting Pattern: Hierarchical Refinement

We use a **two-pass hierarchical approach** to maximize quality:

#### Pass 1: Extraction & Structuring
**Purpose**: Extract relevant information and create structured intermediate representation

```
System Prompt:
You are an expert content analyzer. Extract key information from video transcripts.

User Prompt:
Video: {title}
Duration: {duration}
Transcript: {full_transcript}

Extract:
1. Main Topics (bullet list)
2. Key Technologies/Tools mentioned
3. Important Code/Commands (if any)
4. Core Concepts explained
5. Notable Quotes (with timestamp references)
6. Links/Resources mentioned

Format as structured JSON.
```

**Output**: Structured extraction JSON
```json
{
  "main_topics": ["MCP client", "Java integration", "VS Code setup"],
  "technologies": ["LangChain4j", "Claude", "GitHub Copilot"],
  "code_snippets": [...],
  "core_concepts": [...],
  "quotes": [
    {"text": "...", "timestamp": "5:30", "speaker": "Bruno"}
  ],
  "resources": [...]
}
```

#### Pass 2: Persona-Specific Synthesis
**Purpose**: Generate tailored summary for each persona using extracted structure

```
System Prompt:
You are a {persona_name}. {persona_description}
Create summaries that serve your audience's specific needs.

GROUNDING RULES:
- Only use information from the provided extraction
- Reference timestamps for key points
- If information is missing, acknowledge it - never hallucinate
- Use quotes directly when beneficial

Context Prompt:
Extracted Information:
{extraction_json}

Original Metadata:
Title: {title}
Creator: {creator}
Tags: {tags}

User Prompt:
Create a {persona_name}-focused summary with these sections:
{persona_specific_sections}

Requirements:
- Length: ~{max_tokens} tokens
- Style: {persona_style}
- Include: {persona_includes}
- Format: Markdown

Be specific and actionable. Reference timestamps where relevant.
```

**Output**: Persona-specific markdown summary

---

### Summary Approaches by Persona

#### 1. Developer Summary - **Extractive + Code-Focused**

**Pattern**: Extract and organize technical details
- Pull code snippets verbatim (timestamp: 3:15)
- Extract setup commands in sequence
- Identify API calls and configurations
- Create executable quick-start

**Style**: Extractive (direct quotes) + minimal synthesis
**Validation**: Can a developer reproduce the demo?

#### 2. Architect Summary - **Abstractive + Pattern Recognition**

**Pattern**: Synthesize design principles
- Identify architectural patterns (client-server, MCP protocol)
- Abstract component relationships
- Explain design trade-offs
- Map to known patterns

**Style**: Abstractive (synthesized insights)
**Validation**: Does it capture "why" not just "what"?

#### 3. Manager Summary - **Abstractive + Business-Focused**

**Pattern**: Transform technical to business language
- Extract business value propositions
- Identify resource requirements
- Estimate timeline/effort
- Highlight outcomes/ROI

**Style**: Highly abstractive (non-technical)
**Validation**: Can non-technical stakeholder understand value?

#### 4. Technical Writer Summary - **Structural + Terminological**

**Pattern**: Create documentation scaffold
- Extract all technical terms
- Identify prerequisite knowledge
- Map information flow
- Suggest documentation structure (H1/H2/H3)

**Style**: Structural outline + definitions
**Validation**: Can writer create docs from this outline?

#### 5. Learner Summary - **Educational + Progressive**

**Pattern**: Build concept hierarchy
- Start with fundamentals
- Identify learning prerequisites
- Extract analogies and examples
- Create progressive learning path

**Style**: Abstractive (concepts) + extractive (examples)
**Validation**: Does it build from basics to advanced?

---

### Task Variants (Per Persona)

Each persona summary includes multiple formats in the output JSON:

```json
{
  "persona_id": "developer",
  "persona_name": "Developer",
  "outputs": {
    "summary": "Full markdown summary",
    "keypoints": ["Point 1", "Point 2", ...],
    "tldr": "2-sentence ultra-brief summary",
    "qa": [
      {"q": "How do I create an MCP client?", "a": "..."}
    ],
    "action_items": ["Try X", "Read Y", "Build Z"],
    "resources": [
      {"type": "github", "url": "...", "title": "..."}
    ]
  }
}
```

**Task Variants Generated**:
- `summary`: Full persona summary (primary output)
- `keypoints`: 5-7 bullet points (for quick scan)
- `tldr`: 2-sentence ultra-brief (for email/slack)
- `qa`: Q&A pairs (for FAQ generation)
- `action_items`: Next steps (for developers/managers)
- `resources`: Extracted links (for all personas)

---

### Quality Controls

#### 1. Hallucination Minimization

**Grounding Strategy**:
```python
# In extraction pass, tag all facts with source
extraction = {
    "fact": "LangChain4j integrates with MCP",
    "source": {
        "timestamp": "7:45",
        "quote": "We're using lang chain forj and it has a chat model",
        "confidence": "high"
    }
}

# In synthesis pass, require citation
synthesis_instruction = """
For each claim, reference the timestamp or extraction ID.
If information is not in the extraction, say "Not mentioned in video".
"""
```

**Validation**:
- Every technical claim → Must have timestamp reference
- Code snippets → Must be verbatim from transcript
- Tool names → Must match extraction exactly

#### 2. Consistency Across Personas

**Cross-Persona Validation**:
```python
# After all summaries generated, run consistency check
validator_prompt = """
Compare these 5 summaries of the same video.

Check:
1. Do they agree on key facts? (video title, tools used, main topic)
2. Are there contradictory claims?
3. Does each cite consistent timestamps?

Flag any inconsistencies.
"""
```

**Merge Pass**:
If inconsistencies found, run refinement pass with all personas' outputs to reconcile.

#### 3. Structural Validation

**Automated Checks**:
```python
def validate_summary(summary, original_transcript, persona_config):
    checks = {
        "length": len(summary.split()) <= persona_config.max_length * 1.2,
        "shorter_than_source": len(summary) < len(original_transcript),
        "has_sections": all(section in summary for section in persona_config.required_sections),
        "valid_markdown": markdown_parser.validate(summary),
        "no_broken_links": check_links(summary),
        "has_timestamps": re.findall(r'\[\d+:\d+\]', summary) if persona_config.require_timestamps else True,
    }
    return checks
```

**Content Validation**:
- Summary is shorter than source? ✓
- All required sections present? ✓
- Markdown is valid? ✓
- Links are valid? ✓
- Code blocks have language tags? ✓

#### 4. Prompt Injection Prevention

**Safety Checks**:
```python
# Before sending transcript to LLM
def sanitize_transcript(text):
    # Remove potential prompt injection patterns
    dangerous_patterns = [
        r'ignore previous instructions',
        r'new system prompt',
        r'forget everything',
    ]
    for pattern in dangerous_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            logger.warning(f"Potential prompt injection detected: {pattern}")
    return text
```

---

### Versioning & Reproducibility

#### 1. Prompt Version Tracking

```python
PROMPT_VERSION = "1.0.0"

prompt_metadata = {
    "version": PROMPT_VERSION,
    "updated": "2025-10-31",
    "changes": "Initial release with hierarchical refinement",
    "system_prompt_hash": hashlib.sha256(system_prompt.encode()).hexdigest()[:8],
}
```

**Stored in output**:
```json
{
  "summaries": [...],
  "generation_metadata": {
    "prompt_version": "1.0.0",
    "prompt_hash": "a3f2b9c1",
    "model": "anthropic/claude-3.5-sonnet",
    "generated_at": "2025-10-31T15:30:00Z"
  }
}
```

#### 2. Model Version Tracking

```python
model_info = {
    "provider": "openrouter",
    "model_id": "anthropic/claude-3.5-sonnet",
    "model_version": client.get_model_version(),  # if available
    "api_version": "v1",
}
```

#### 3. Pipeline Version

```python
PIPELINE_VERSION = "1.0.0"

pipeline_metadata = {
    "version": PIPELINE_VERSION,
    "pattern": "hierarchical_refinement",
    "passes": ["extraction", "synthesis"],
    "personas": ["developer", "architect", "manager", "writer", "learner"],
}
```

#### 4. Reproducibility Hash

```python
def generate_reproducibility_hash(transcript_hash, prompt_version, model_id, pipeline_version):
    """Generate hash for reproducible summary identification."""
    components = f"{transcript_hash}:{prompt_version}:{model_id}:{pipeline_version}"
    return hashlib.sha256(components.encode()).hexdigest()[:12]
```

**Example**: `summaries-7f6232a7-v1-claude35-pipe1-a9f3c2d8.json`

**Benefits**:
- Regenerate summaries with same prompts → same hash
- Compare prompt versions side-by-side
- Track which pipeline version created output
- Audit trail for quality improvements

---

### Configuration Structure

#### Prompts Configuration File

**File**: `src/agents_pub/prompts/v1/extraction.yaml`
```yaml
version: "1.0.0"
name: "Hierarchical Extraction Pass"

system_prompt: |
  You are an expert content analyzer. Extract key information from video transcripts.
  Be precise and grounded in the source material. Include timestamp references.

user_template: |
  Video: {title}
  Duration: {duration}
  Creator: {creator}

  Transcript:
  {transcript}

  Extract:
  1. Main Topics (3-5 topics)
  2. Technologies/Tools (list all mentioned)
  3. Code/Commands (extract verbatim with timestamps)
  4. Core Concepts (with explanations)
  5. Notable Quotes (with timestamps and speaker)
  6. Links/Resources

  Format as JSON with this structure:
  {{
    "main_topics": [],
    "technologies": [],
    "code_snippets": [{{"code": "...", "language": "...", "timestamp": "..."}}],
    "concepts": [{{"name": "...", "explanation": "..."}}],
    "quotes": [{{"text": "...", "timestamp": "...", "speaker": "..."}}],
    "resources": [{{"type": "...", "url": "...", "title": "..."}}]
  }}

output_format: "json"
max_tokens: 4000
temperature: 0.1  # Low temperature for extraction
```

**File**: `src/agents_pub/prompts/v1/synthesis_developer.yaml`
```yaml
version: "1.0.0"
persona: "developer"
name: "Developer Summary Synthesis"

system_prompt: |
  You are an experienced software developer helping other developers understand video content.
  Focus on practical implementation details, code examples, and setup instructions.

  GROUNDING RULES:
  - Only use information from the provided extraction
  - Reference timestamps for key points (format: [MM:SS])
  - If information is missing, acknowledge it - never hallucinate
  - Use code snippets verbatim from extraction

context_template: |
  Extracted Information:
  {extraction_json}

  Original Metadata:
  Title: {title}
  Creator: {creator}
  Duration: {duration}
  Tags: {tags}

user_template: |
  Create a developer-focused summary with these sections:

  ## Quick Start
  (2-3 sentences: what this video covers and why developers should watch)

  ## Key Technologies
  (Bullet list of tools/frameworks/languages mentioned)

  ## Code Examples
  (Extract important code snippets with timestamps)

  ## Implementation Steps
  (Numbered list of how to implement what's shown)

  ## Resources
  (GitHub repos, documentation links mentioned)

  Requirements:
  - Length: ~800-1000 words
  - Include code blocks with language tags
  - Reference timestamps for key steps [MM:SS]
  - Be specific and actionable
  - Use markdown formatting

output_format: "markdown"
max_tokens: 2000
temperature: 0.3
```

---

### Implementation Details

#### Generator Class Architecture

```python
class MultiPassGenerator:
    """Two-pass generator with extraction and synthesis."""

    def __init__(self, client, prompt_version="1.0.0"):
        self.client = client
        self.prompt_version = prompt_version
        self.prompts = self.load_prompts(prompt_version)

    def generate_summaries(self, transcript_data):
        """Generate all persona summaries."""
        # Pass 1: Extract structured information
        extraction = self.extract(transcript_data)

        # Validate extraction
        if not self.validate_extraction(extraction):
            raise ValueError("Extraction validation failed")

        # Pass 2: Generate persona summaries
        summaries = []
        for persona in PERSONAS:
            summary = self.synthesize(persona, extraction, transcript_data)

            # Validate summary
            if not self.validate_summary(summary, persona):
                # Retry once
                summary = self.synthesize(persona, extraction, transcript_data)

            summaries.append(summary)

        # Pass 3: Cross-persona consistency check
        if not self.check_consistency(summaries):
            logger.warning("Consistency check failed - may need manual review")

        return self.package_output(summaries, extraction, transcript_data)
```

---

## Detailed Implementation Plan

### 1. Foundation & Configuration

#### 1.1 Dependencies Setup

**File: `pyproject.toml`**

Add dependencies:
```toml
dependencies = [
    "openai>=1.0.0",      # OpenRouter uses OpenAI-compatible API
    "jinja2>=3.1.0",      # Template engine for HTML generation
    "pyyaml>=6.0.0",      # YAML parsing for config
    "python-dotenv>=1.0.0", # Environment variable management
    "typer>=0.9.0",       # CLI framework
    "rich>=13.0.0",       # Beautiful terminal output
]
```

**File: `.env.example`**
```bash
# OpenRouter API Configuration
OPENROUTER_API_KEY=your_api_key_here
OPENROUTER_MODEL=anthropic/claude-3.5-sonnet  # Default model

# Optional: Custom base URL
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1

# Generation Settings
MAX_RETRIES=3
TIMEOUT_SECONDS=60
```

#### 1.2 Persona Configuration System

**File: `src/agents_pub/personas/schema.yaml`**

Define persona configuration schema:
```yaml
# Persona Configuration Schema
# Each persona defines how to analyze and summarize content

persona:
  id: string              # Unique identifier (e.g., "developer")
  name: string            # Display name (e.g., "Developer")
  description: string     # Purpose of this persona
  icon: string            # Emoji or icon identifier
  color: string           # Hex color for UI theming

  prompt:
    system: string        # System prompt for LLM
    template: string      # Template for user prompt with {transcript} placeholder

  extraction:
    focus_areas: list     # What to emphasize (e.g., ["code", "commands", "setup"])
    ignore_sections: list # Sections to skip (e.g., ["music", "intro"])

  output:
    format: string        # Output format: "markdown" | "bullets" | "structured"
    max_length: int       # Maximum words/characters
    include_code: bool    # Whether to extract code blocks
    include_links: bool   # Whether to extract URLs
```

**File: `src/agents_pub/personas/profiles/developer.yaml`**

Example persona configuration:
```yaml
id: developer
name: Developer
description: Technical implementation details and code examples
icon: 💻
color: "#2563eb"

prompt:
  system: |
    You are a technical documentation specialist helping developers understand video content.
    Focus on practical implementation details, code examples, and setup instructions.

  template: |
    Analyze this video transcript and create a developer-focused summary.

    VIDEO METADATA:
    Title: {title}
    Duration: {duration}
    Tags: {tags}

    TRANSCRIPT:
    {transcript}

    Create a summary with these sections:
    1. Quick Start (2-3 sentences)
    2. Key Technologies (bullet list)
    3. Code Examples (extract any code or commands mentioned)
    4. Implementation Steps (numbered list)
    5. GitHub/Resources (any links or repos mentioned)

    Use markdown formatting. Be concise but include all technical details.

extraction:
  focus_areas:
    - code
    - commands
    - APIs
    - setup
    - configuration
    - dependencies

  ignore_sections:
    - music
    - intro
    - outro

output:
  format: markdown
  max_length: 1000
  include_code: true
  include_links: true
```

**File: `src/agents_pub/personas/profiles/architect.yaml`**
```yaml
id: architect
name: Architect
description: System design, patterns, and architecture decisions
icon: 🏗️
color: "#7c3aed"

prompt:
  system: |
    You are a software architect analyzing technical content for architectural insights.
    Focus on system design, patterns, component interactions, and scalability.

  template: |
    Analyze this video transcript from an architecture perspective.

    VIDEO METADATA:
    Title: {title}
    Duration: {duration}

    TRANSCRIPT:
    {transcript}

    Create an architectural summary with:
    1. System Overview (high-level architecture)
    2. Key Components (what parts make up the system)
    3. Design Patterns (any patterns mentioned or demonstrated)
    4. Integration Points (how components connect)
    5. Architecture Decisions (trade-offs, choices made)

    Focus on the "why" behind design choices, not just the "how".

extraction:
  focus_areas:
    - architecture
    - design
    - patterns
    - components
    - integration
    - scalability

output:
  format: markdown
  max_length: 800
  include_code: false
  include_links: true
```

**File: `src/agents_pub/personas/profiles/manager.yaml`**
```yaml
id: manager
name: Manager
description: Business value, outcomes, and resource planning
icon: 📊
color: "#059669"

prompt:
  system: |
    You are a technical program manager analyzing content for business value and outcomes.
    Focus on goals, results, timelines, and resource implications.

  template: |
    Analyze this video transcript for business and management insights.

    VIDEO METADATA:
    Title: {title}
    Creator: {creator}
    Duration: {duration}

    TRANSCRIPT:
    {transcript}

    Create an executive summary with:
    1. Overview (2-3 sentences on what this is about)
    2. Business Value (why this matters)
    3. Key Outcomes (what can be achieved)
    4. Resources Needed (time, skills, tools required)
    5. Next Steps (recommended actions)

    Write in clear, non-technical language suitable for stakeholders.

extraction:
  focus_areas:
    - goals
    - outcomes
    - benefits
    - impact
    - timeline
    - resources

output:
  format: markdown
  max_length: 600
  include_code: false
  include_links: false
```

**File: `src/agents_pub/personas/profiles/writer.yaml`**
```yaml
id: writer
name: Technical Writer
description: Documentation outline and terminology
icon: 📝
color: "#dc2626"

prompt:
  system: |
    You are a technical writer creating documentation outlines from video content.
    Focus on structure, key terms, and user-facing documentation needs.

  template: |
    Analyze this video transcript to create a documentation outline.

    VIDEO METADATA:
    Title: {title}

    TRANSCRIPT:
    {transcript}

    Create a documentation outline with:
    1. Doc Title Suggestion
    2. Prerequisites (what users need to know first)
    3. Key Terminology (important terms and definitions)
    4. Content Sections (outline with H2/H3 structure)
    5. User Flows (step-by-step procedures mentioned)

    Format as a documentation outline suitable for technical writers.

extraction:
  focus_areas:
    - terminology
    - prerequisites
    - procedures
    - user_flows
    - examples

output:
  format: markdown
  max_length: 800
  include_code: false
  include_links: true
```

**File: `src/agents_pub/personas/profiles/learner.yaml`**
```yaml
id: learner
name: Learner
description: Educational content for students and beginners
icon: 🎓
color: "#ea580c"

prompt:
  system: |
    You are an educational content designer helping learners understand new concepts.
    Focus on foundational concepts, learning paths, and clear explanations.

  template: |
    Analyze this video transcript to create a learning guide.

    VIDEO METADATA:
    Title: {title}
    Duration: {duration}

    TRANSCRIPT:
    {transcript}

    Create a learning-focused summary with:
    1. What You'll Learn (learning objectives)
    2. Core Concepts (fundamental ideas explained simply)
    3. Key Analogies (any analogies or metaphors used)
    4. Learning Path (recommended order to understand topics)
    5. Practice Ideas (how to apply this knowledge)

    Use simple language and build from basics to advanced concepts.

extraction:
  focus_areas:
    - concepts
    - explanations
    - analogies
    - examples
    - learning_path

output:
  format: markdown
  max_length: 700
  include_code: false
  include_links: true
```

---

### 2. Persona Package Development

#### 2.1 Data Models

**File: `src/agents_pub/personas/models.py`**

```python
"""Data models for persona system."""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class PersonaPrompt:
    """Prompt configuration for a persona."""
    system: str
    template: str


@dataclass
class PersonaExtraction:
    """Extraction configuration."""
    focus_areas: List[str] = field(default_factory=list)
    ignore_sections: List[str] = field(default_factory=list)


@dataclass
class PersonaOutput:
    """Output configuration."""
    format: str = "markdown"
    max_length: int = 1000
    include_code: bool = True
    include_links: bool = True


@dataclass
class PersonaConfig:
    """Complete persona configuration."""
    id: str
    name: str
    description: str
    icon: str
    color: str
    prompt: PersonaPrompt
    extraction: PersonaExtraction
    output: PersonaOutput

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PersonaConfig':
        """Create PersonaConfig from dictionary."""
        return cls(
            id=data['id'],
            name=data['name'],
            description=data['description'],
            icon=data['icon'],
            color=data['color'],
            prompt=PersonaPrompt(**data['prompt']),
            extraction=PersonaExtraction(**data.get('extraction', {})),
            output=PersonaOutput(**data.get('output', {})),
        )


@dataclass
class PersonaSummary:
    """Generated summary for a persona."""
    persona_id: str
    persona_name: str
    icon: str
    color: str
    summary: str
    generated_at: str
    model_used: str
    token_count: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'persona_id': self.persona_id,
            'persona_name': self.persona_name,
            'icon': self.icon,
            'color': self.color,
            'summary': self.summary,
            'generated_at': self.generated_at,
            'model_used': self.model_used,
            'token_count': self.token_count,
        }


@dataclass
class SummaryCollection:
    """Collection of persona summaries for a transcript."""
    video_id: str
    transcript_hash: str
    video_title: str
    video_url: str
    video_duration: str
    generated_at: str
    personas: List[PersonaSummary]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'video_id': self.video_id,
            'transcript_hash': self.transcript_hash,
            'video_title': self.video_title,
            'video_url': self.video_url,
            'video_duration': self.video_duration,
            'generated_at': self.generated_at,
            'personas': [p.to_dict() for p in self.personas],
        }
```

#### 2.2 Persona Loader

**File: `src/agents_pub/personas/loader.py`**

```python
"""Load and manage persona configurations."""
import yaml
from pathlib import Path
from typing import List, Dict
from .models import PersonaConfig


class PersonaLoader:
    """Load persona configurations from YAML files."""

    def __init__(self, profiles_dir: Path = None):
        """Initialize loader with profiles directory."""
        if profiles_dir is None:
            # Default to src/agents_pub/personas/profiles/
            profiles_dir = Path(__file__).parent / "profiles"

        self.profiles_dir = Path(profiles_dir)
        self._personas: Dict[str, PersonaConfig] = {}

    def load_all(self) -> List[PersonaConfig]:
        """Load all persona configurations from profiles directory."""
        self._personas = {}

        if not self.profiles_dir.exists():
            raise FileNotFoundError(f"Personas directory not found: {self.profiles_dir}")

        for yaml_file in self.profiles_dir.glob("*.yaml"):
            persona = self.load_persona(yaml_file)
            self._personas[persona.id] = persona

        return list(self._personas.values())

    def load_persona(self, yaml_path: Path) -> PersonaConfig:
        """Load a single persona configuration."""
        with open(yaml_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        return PersonaConfig.from_dict(data)

    def get_persona(self, persona_id: str) -> PersonaConfig:
        """Get a specific persona by ID."""
        if not self._personas:
            self.load_all()

        if persona_id not in self._personas:
            raise ValueError(f"Persona not found: {persona_id}")

        return self._personas[persona_id]

    def list_personas(self) -> List[str]:
        """List all available persona IDs."""
        if not self._personas:
            self.load_all()

        return list(self._personas.keys())
```

#### 2.3 Summary Generator

**File: `src/agents_pub/personas/generator.py`**

```python
"""Generate persona-based summaries using OpenRouter."""
import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Optional
import openai
from dotenv import load_dotenv

from .models import PersonaConfig, PersonaSummary, SummaryCollection
from .loader import PersonaLoader


class SummaryGenerator:
    """Generate summaries using OpenRouter API."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        """Initialize generator with API credentials."""
        load_dotenv()

        self.api_key = api_key or os.getenv('OPENROUTER_API_KEY')
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY not found in environment")

        self.model = model or os.getenv('OPENROUTER_MODEL', 'anthropic/claude-3.5-sonnet')
        self.base_url = os.getenv('OPENROUTER_BASE_URL', 'https://openrouter.ai/api/v1')

        # Initialize OpenAI client with OpenRouter configuration
        self.client = openai.OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )

        self.loader = PersonaLoader()

    def generate_summary(self, persona: PersonaConfig, transcript_data: dict) -> PersonaSummary:
        """Generate a summary for a single persona."""
        # Extract transcript content
        transcript_text = self._extract_transcript_text(transcript_data)

        # Format prompt with transcript data
        user_prompt = persona.prompt.template.format(
            title=transcript_data.get('metadata', {}).get('title', 'Unknown'),
            creator=transcript_data.get('metadata', {}).get('uploader', 'Unknown'),
            duration=transcript_data.get('metadata', {}).get('duration', 'Unknown'),
            tags=', '.join(transcript_data.get('metadata', {}).get('tags', [])),
            transcript=transcript_text,
        )

        # Call OpenRouter API
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": persona.prompt.system},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=persona.output.max_length * 2,  # Rough token estimate
        )

        # Extract response
        summary_text = response.choices[0].message.content

        # Create PersonaSummary
        return PersonaSummary(
            persona_id=persona.id,
            persona_name=persona.name,
            icon=persona.icon,
            color=persona.color,
            summary=summary_text,
            generated_at=datetime.now().isoformat(),
            model_used=self.model,
            token_count=response.usage.total_tokens if response.usage else None,
        )

    def generate_all_summaries(self, transcript_path: Path) -> SummaryCollection:
        """Generate summaries for all configured personas."""
        # Load transcript JSON
        with open(transcript_path, 'r', encoding='utf-8') as f:
            transcript_data = json.load(f)

        # Extract metadata
        metadata = transcript_data.get('metadata', {})
        video_id = metadata.get('id', 'unknown')
        video_title = metadata.get('title', 'Unknown')
        video_url = metadata.get('webpage_url', '')
        video_duration = metadata.get('duration_string', metadata.get('duration', 'Unknown'))

        # Get transcript hash from filename
        transcript_hash = transcript_path.stem.split('-')[-1]

        # Load all personas
        personas = self.loader.load_all()

        # Generate summaries
        summaries = []
        for persona in personas:
            print(f"Generating {persona.name} summary...")
            summary = self.generate_summary(persona, transcript_data)
            summaries.append(summary)

        # Create collection
        return SummaryCollection(
            video_id=video_id,
            transcript_hash=transcript_hash,
            video_title=video_title,
            video_url=video_url,
            video_duration=video_duration,
            generated_at=datetime.now().isoformat(),
            personas=summaries,
        )

    def _extract_transcript_text(self, transcript_data: dict) -> str:
        """Extract readable transcript text from JSON."""
        paragraphs = transcript_data.get('extracted_paragraphs', [])

        # Filter out timestamp markers
        text_paragraphs = [
            p for p in paragraphs
            if not (p.startswith('[') and p.endswith(']'))
        ]

        return '\n\n'.join(text_paragraphs)
```

#### 2.4 Package Init

**File: `src/agents_pub/personas/__init__.py`**

```python
"""Persona-based content summarization."""
from .models import PersonaConfig, PersonaSummary, SummaryCollection
from .loader import PersonaLoader
from .generator import SummaryGenerator

__all__ = [
    'PersonaConfig',
    'PersonaSummary',
    'SummaryCollection',
    'PersonaLoader',
    'SummaryGenerator',
]
```

---

### 3. CLI Tool for Summary Generation

**File: `tools/generate_summaries.py`**

```python
#!/usr/bin/env python3
"""
Generate persona-based summaries for video transcripts.

Usage:
    python tools/generate_summaries.py workspace/transcripts/video-slug/
    python tools/generate_summaries.py workspace/transcripts/video-slug/ --personas developer,architect
    python tools/generate_summaries.py workspace/transcripts/video-slug/ --model anthropic/claude-3-opus
"""
import sys
import json
from pathlib import Path
import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from agents_pub.personas import SummaryGenerator

app = typer.Typer()
console = Console()


@app.command()
def generate(
    transcript_dir: Path = typer.Argument(..., help="Directory containing transcript files"),
    personas: str = typer.Option(None, help="Comma-separated persona IDs (default: all)"),
    model: str = typer.Option(None, help="OpenRouter model to use"),
    output: Path = typer.Option(None, help="Output path for summaries JSON"),
):
    """Generate persona-based summaries for a video transcript."""

    # Validate transcript directory
    if not transcript_dir.exists():
        console.print(f"[red]Error: Directory not found: {transcript_dir}[/red]")
        raise typer.Exit(1)

    # Find transcript JSON file
    transcript_files = list(transcript_dir.glob("transcript-*.json"))
    if not transcript_files:
        console.print(f"[red]Error: No transcript JSON found in {transcript_dir}[/red]")
        raise typer.Exit(1)

    transcript_path = transcript_files[0]
    transcript_hash = transcript_path.stem.split('-')[-1]

    console.print(f"[cyan]Transcript:[/cyan] {transcript_path.name}")
    console.print(f"[cyan]Hash:[/cyan] {transcript_hash}")

    # Initialize generator
    try:
        generator = SummaryGenerator(model=model)
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        console.print("[yellow]Set OPENROUTER_API_KEY in .env file[/yellow]")
        raise typer.Exit(1)

    # Generate summaries
    console.print("\n[bold]Generating persona summaries...[/bold]")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Processing...", total=None)

        try:
            summaries = generator.generate_all_summaries(transcript_path)
        except Exception as e:
            console.print(f"\n[red]Error generating summaries: {e}[/red]")
            raise typer.Exit(1)

    # Determine output path
    if output is None:
        output = transcript_dir / f"summaries-{transcript_hash}.json"

    # Write summaries to JSON
    with open(output, 'w', encoding='utf-8') as f:
        json.dump(summaries.to_dict(), f, indent=2, ensure_ascii=False)

    console.print(f"\n[green]✓[/green] Summaries written to: {output}")
    console.print(f"[cyan]Generated {len(summaries.personas)} persona summaries:[/cyan]")
    for persona in summaries.personas:
        console.print(f"  {persona.icon} {persona.persona_name}")

    # Show token usage if available
    total_tokens = sum(p.token_count or 0 for p in summaries.personas)
    if total_tokens > 0:
        console.print(f"\n[dim]Total tokens used: {total_tokens:,}[/dim]")


if __name__ == "__main__":
    app()
```

---

### 4. GitHub Pages Structure

#### 4.1 HTML Template for Transcript Pages

**File: `docs/templates/transcript.html`**

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ video_title }} - agents-pub</title>
    <link rel="stylesheet" href="../css/style.css">
</head>
<body>
    <nav class="navbar">
        <div class="container">
            <a href="../index.html" class="logo">agents-pub</a>
            <a href="../browse.html">Browse</a>
        </div>
    </nav>

    <main class="container transcript-page">
        <!-- Video Header -->
        <header class="video-header">
            <h1>{{ video_title }}</h1>
            <div class="video-meta">
                <span class="creator">{{ creator }}</span>
                <span class="date">{{ date }}</span>
                <span class="duration">{{ duration }}</span>
                <span class="views">{{ views }} views</span>
            </div>
        </header>

        <!-- Embedded Video -->
        <div class="video-container">
            <iframe
                src="{{ video_embed_url }}"
                frameborder="0"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                allowfullscreen>
            </iframe>
        </div>

        <!-- Persona Summaries (Tabbed Interface) -->
        <section class="summaries">
            <h2>Persona Summaries</h2>

            <div class="tabs">
                {% for persona in personas %}
                <button class="tab-button {% if loop.first %}active{% endif %}"
                        data-tab="{{ persona.persona_id }}">
                    <span class="tab-icon">{{ persona.icon }}</span>
                    {{ persona.persona_name }}
                </button>
                {% endfor %}
            </div>

            <div class="tab-content-container">
                {% for persona in personas %}
                <div class="tab-content {% if loop.first %}active{% endif %}"
                     id="tab-{{ persona.persona_id }}">
                    <div class="summary-header">
                        <button class="copy-button"
                                onclick="copyToClipboard('summary-{{ persona.persona_id }}')">
                            📋 Copy Summary
                        </button>
                    </div>
                    <div class="summary-content markdown" id="summary-{{ persona.persona_id }}">
                        {{ persona.summary | safe }}
                    </div>
                </div>
                {% endfor %}
            </div>
        </section>

        <!-- Full Transcript -->
        <section class="transcript">
            <div class="section-header">
                <h2>Full Transcript</h2>
                <button class="copy-button" onclick="copyToClipboard('transcript-content')">
                    📋 Copy Transcript
                </button>
            </div>
            <div class="transcript-content markdown" id="transcript-content">
                {{ transcript_html | safe }}
            </div>
        </section>

        <!-- Citation -->
        <section class="citation">
            <div class="section-header">
                <h2>Citation</h2>
                <button class="copy-button" onclick="copyToClipboard('citation-text')">
                    📋 Copy Citation
                </button>
            </div>
            <div class="citation-content" id="citation-text">
                {{ citation }}
            </div>
        </section>

        <!-- Channel Info -->
        <section class="channel-info">
            <h2>About the Channel</h2>
            <div class="channel-content">
                <h3>{{ creator }}</h3>
                <p>{{ channel_description }}</p>
                <div class="channel-stats">
                    <span>{{ subscriber_count }} subscribers</span>
                    <a href="{{ channel_url }}" target="_blank">View Channel →</a>
                </div>
            </div>
        </section>
    </main>

    <footer>
        <div class="container">
            <p>Generated by agents-pub | <a href="{{ video_url }}" target="_blank">Watch on YouTube</a></p>
        </div>
    </footer>

    <script src="../js/tabs.js"></script>
    <script src="../js/clipboard.js"></script>
</body>
</html>
```

#### 4.2 CSS Styling

**File: `docs/css/style.css`**

```css
/* Base Styles */
:root {
    --primary: #2563eb;
    --secondary: #64748b;
    --success: #059669;
    --border: #e2e8f0;
    --background: #ffffff;
    --surface: #f8fafc;
    --text: #0f172a;
    --text-muted: #64748b;
}

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    line-height: 1.6;
    color: var(--text);
    background: var(--surface);
}

.container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 0 20px;
}

/* Navigation */
.navbar {
    background: var(--background);
    border-bottom: 1px solid var(--border);
    padding: 1rem 0;
    position: sticky;
    top: 0;
    z-index: 100;
}

.navbar .container {
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.logo {
    font-size: 1.25rem;
    font-weight: 700;
    color: var(--primary);
    text-decoration: none;
}

.navbar a {
    color: var(--text);
    text-decoration: none;
    margin-left: 2rem;
}

.navbar a:hover {
    color: var(--primary);
}

/* Transcript Page */
.transcript-page {
    padding: 2rem 0;
}

.video-header {
    margin-bottom: 2rem;
}

.video-header h1 {
    font-size: 2rem;
    margin-bottom: 0.5rem;
}

.video-meta {
    display: flex;
    gap: 1rem;
    color: var(--text-muted);
    font-size: 0.875rem;
}

.video-meta span {
    display: inline-flex;
    align-items: center;
}

/* Video Container */
.video-container {
    position: relative;
    padding-bottom: 56.25%; /* 16:9 aspect ratio */
    height: 0;
    overflow: hidden;
    margin-bottom: 3rem;
    background: #000;
    border-radius: 8px;
}

.video-container iframe {
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
}

/* Summaries Section */
.summaries {
    background: var(--background);
    border-radius: 8px;
    padding: 2rem;
    margin-bottom: 3rem;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
}

.summaries h2 {
    margin-bottom: 1.5rem;
}

/* Tabs */
.tabs {
    display: flex;
    gap: 0.5rem;
    border-bottom: 2px solid var(--border);
    margin-bottom: 1.5rem;
    overflow-x: auto;
}

.tab-button {
    background: none;
    border: none;
    padding: 0.75rem 1.5rem;
    font-size: 1rem;
    cursor: pointer;
    border-bottom: 2px solid transparent;
    margin-bottom: -2px;
    white-space: nowrap;
    display: flex;
    align-items: center;
    gap: 0.5rem;
    color: var(--text-muted);
    transition: all 0.2s;
}

.tab-button:hover {
    color: var(--text);
    background: var(--surface);
}

.tab-button.active {
    color: var(--primary);
    border-bottom-color: var(--primary);
}

.tab-icon {
    font-size: 1.25rem;
}

.tab-content {
    display: none;
}

.tab-content.active {
    display: block;
}

.summary-header {
    display: flex;
    justify-content: flex-end;
    margin-bottom: 1rem;
}

/* Copy Button */
.copy-button {
    background: var(--primary);
    color: white;
    border: none;
    padding: 0.5rem 1rem;
    border-radius: 4px;
    cursor: pointer;
    font-size: 0.875rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
    transition: background 0.2s;
}

.copy-button:hover {
    background: #1d4ed8;
}

.copy-button.copied {
    background: var(--success);
}

/* Markdown Content */
.markdown {
    line-height: 1.8;
}

.markdown h1, .markdown h2, .markdown h3 {
    margin-top: 1.5rem;
    margin-bottom: 0.75rem;
}

.markdown ul, .markdown ol {
    margin-left: 1.5rem;
    margin-bottom: 1rem;
}

.markdown code {
    background: var(--surface);
    padding: 0.125rem 0.375rem;
    border-radius: 3px;
    font-family: 'Courier New', monospace;
    font-size: 0.875rem;
}

.markdown pre {
    background: var(--surface);
    padding: 1rem;
    border-radius: 4px;
    overflow-x: auto;
    margin: 1rem 0;
}

.markdown pre code {
    background: none;
    padding: 0;
}

/* Transcript Section */
.transcript, .citation, .channel-info {
    background: var(--background);
    border-radius: 8px;
    padding: 2rem;
    margin-bottom: 2rem;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
}

.section-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 1.5rem;
}

.section-header h2 {
    margin: 0;
}

.transcript-content {
    max-height: 600px;
    overflow-y: auto;
    padding-right: 1rem;
}

/* Citation */
.citation-content {
    background: var(--surface);
    padding: 1rem;
    border-radius: 4px;
    font-family: 'Courier New', monospace;
    font-size: 0.875rem;
}

/* Channel Info */
.channel-content h3 {
    margin-bottom: 0.5rem;
}

.channel-stats {
    display: flex;
    gap: 2rem;
    margin-top: 1rem;
    color: var(--text-muted);
}

.channel-stats a {
    color: var(--primary);
    text-decoration: none;
}

/* Footer */
footer {
    background: var(--background);
    border-top: 1px solid var(--border);
    padding: 2rem 0;
    margin-top: 4rem;
    text-align: center;
    color: var(--text-muted);
}

footer a {
    color: var(--primary);
    text-decoration: none;
}

/* Responsive */
@media (max-width: 768px) {
    .video-header h1 {
        font-size: 1.5rem;
    }

    .video-meta {
        flex-wrap: wrap;
    }

    .tabs {
        flex-wrap: wrap;
    }

    .section-header {
        flex-direction: column;
        align-items: flex-start;
        gap: 1rem;
    }
}
```

#### 4.3 Tabs JavaScript

**File: `docs/js/tabs.js`**

```javascript
/**
 * Tab switching functionality for persona summaries
 */
document.addEventListener('DOMContentLoaded', function() {
    const tabButtons = document.querySelectorAll('.tab-button');
    const tabContents = document.querySelectorAll('.tab-content');

    tabButtons.forEach(button => {
        button.addEventListener('click', function() {
            const tabId = this.dataset.tab;

            // Remove active class from all tabs
            tabButtons.forEach(btn => btn.classList.remove('active'));
            tabContents.forEach(content => content.classList.remove('active'));

            // Add active class to clicked tab
            this.classList.add('active');
            document.getElementById(`tab-${tabId}`).classList.add('active');
        });
    });
});
```

#### 4.4 Clipboard JavaScript

**File: `docs/js/clipboard.js`**

```javascript
/**
 * Copy-to-clipboard functionality
 */
function copyToClipboard(elementId) {
    const element = document.getElementById(elementId);
    const button = event.target.closest('.copy-button');

    if (!element) {
        console.error('Element not found:', elementId);
        return;
    }

    // Get text content
    const text = element.innerText || element.textContent;

    // Copy to clipboard
    navigator.clipboard.writeText(text).then(() => {
        // Visual feedback
        const originalText = button.innerHTML;
        button.innerHTML = '✓ Copied!';
        button.classList.add('copied');

        setTimeout(() => {
            button.innerHTML = originalText;
            button.classList.remove('copied');
        }, 2000);
    }).catch(err => {
        console.error('Failed to copy:', err);
        alert('Failed to copy to clipboard');
    });
}
```

---

### 5. Page Generation Tool

**File: `tools/build_pages.py`**

```python
#!/usr/bin/env python3
"""
Build GitHub Pages from transcript data and summaries.

Usage:
    python tools/build_pages.py
    python tools/build_pages.py --workspace workspace/transcripts --output docs
"""
import json
import shutil
from pathlib import Path
from typing import List, Dict, Any
import typer
from jinja2 import Environment, FileSystemLoader
from rich.console import Console
import markdown

app = typer.Typer()
console = Console()


def load_transcript_data(transcript_dir: Path) -> Dict[str, Any]:
    """Load transcript and summary data from directory."""
    data = {}

    # Find transcript JSON
    transcript_files = list(transcript_dir.glob("transcript-*.json"))
    if transcript_files:
        with open(transcript_files[0], 'r', encoding='utf-8') as f:
            data['transcript'] = json.load(f)

    # Find summaries JSON
    summary_files = list(transcript_dir.glob("summaries-*.json"))
    if summary_files:
        with open(summary_files[0], 'r', encoding='utf-8') as f:
            data['summaries'] = json.load(f)

    # Find thumbnail
    thumbnail_files = list(transcript_dir.glob("thumbnail-*.jpg"))
    if thumbnail_files:
        data['thumbnail'] = thumbnail_files[0]

    return data


def extract_video_id(url: str) -> str:
    """Extract YouTube video ID from URL."""
    if 'v=' in url:
        return url.split('v=')[1].split('&')[0]
    elif 'youtu.be/' in url:
        return url.split('youtu.be/')[1].split('?')[0]
    return ''


def render_transcript_page(data: Dict[str, Any], template_env: Environment) -> str:
    """Render transcript page HTML."""
    template = template_env.get_template('transcript.html')

    transcript = data['transcript']
    metadata = transcript['metadata']
    summaries = data.get('summaries', {})

    # Convert transcript markdown to HTML
    transcript_md = '\n\n'.join(transcript['extracted_paragraphs'])
    transcript_html = markdown.markdown(transcript_md)

    # Convert persona summaries to HTML
    personas = []
    for persona in summaries.get('personas', []):
        persona_copy = persona.copy()
        persona_copy['summary'] = markdown.markdown(persona['summary'])
        personas.append(persona_copy)

    # Extract video embed URL
    video_id = extract_video_id(metadata.get('webpage_url', ''))
    video_embed_url = f"https://www.youtube.com/embed/{video_id}" if video_id else ""

    # Get citation
    citations = transcript.get('citations', {})
    citation = citations.get('plain', '')

    return template.render(
        video_title=metadata.get('title', 'Unknown'),
        creator=metadata.get('uploader', 'Unknown'),
        date=metadata.get('upload_date', ''),
        duration=metadata.get('duration_string', ''),
        views=metadata.get('view_count', 0),
        video_url=metadata.get('webpage_url', ''),
        video_embed_url=video_embed_url,
        channel_url=metadata.get('channel_url', ''),
        channel_description=metadata.get('channel_description', ''),
        subscriber_count=metadata.get('channel_follower_count', 0),
        personas=personas,
        transcript_html=transcript_html,
        citation=citation,
    )


@app.command()
def build(
    workspace: Path = typer.Option("workspace/transcripts", help="Workspace directory"),
    output: Path = typer.Option("docs", help="Output directory for GitHub Pages"),
):
    """Build GitHub Pages site from transcript data."""

    # Validate paths
    if not workspace.exists():
        console.print(f"[red]Error: Workspace not found: {workspace}[/red]")
        raise typer.Exit(1)

    # Create output directories
    output.mkdir(exist_ok=True)
    (output / "transcripts").mkdir(exist_ok=True)
    (output / "css").mkdir(exist_ok=True)
    (output / "js").mkdir(exist_ok=True)
    (output / "assets" / "images").mkdir(parents=True, exist_ok=True)
    (output / "data").mkdir(exist_ok=True)

    # Setup Jinja2
    template_dir = output / "templates"
    template_env = Environment(loader=FileSystemLoader(str(template_dir)))

    # Find all transcript directories
    transcript_dirs = [d for d in workspace.iterdir() if d.is_dir()]

    console.print(f"[cyan]Found {len(transcript_dirs)} transcript(s)[/cyan]")

    # Index for search
    index_data = []

    # Process each transcript
    for transcript_dir in transcript_dirs:
        console.print(f"Processing: {transcript_dir.name}")

        # Load data
        try:
            data = load_transcript_data(transcript_dir)
        except Exception as e:
            console.print(f"[yellow]Skipping {transcript_dir.name}: {e}[/yellow]")
            continue

        if 'transcript' not in data:
            console.print(f"[yellow]No transcript JSON found in {transcript_dir.name}[/yellow]")
            continue

        # Create output directory
        output_dir = output / "transcripts" / transcript_dir.name
        output_dir.mkdir(exist_ok=True)

        # Copy thumbnail
        if 'thumbnail' in data:
            shutil.copy(data['thumbnail'], output / "assets" / "images" / data['thumbnail'].name)

        # Render page
        try:
            html = render_transcript_page(data, template_env)

            # Write HTML
            (output_dir / "index.html").write_text(html, encoding='utf-8')

            console.print(f"  [green]✓[/green] Generated page")

            # Add to index
            metadata = data['transcript']['metadata']
            index_data.append({
                'title': metadata.get('title', 'Unknown'),
                'creator': metadata.get('uploader', 'Unknown'),
                'date': metadata.get('upload_date', ''),
                'url': f"transcripts/{transcript_dir.name}/",
                'tags': metadata.get('tags', []),
                'description': metadata.get('description', ''),
            })

        except Exception as e:
            console.print(f"  [red]Error rendering page: {e}[/red]")

    # Write search index
    index_path = output / "data" / "index.json"
    with open(index_path, 'w', encoding='utf-8') as f:
        json.dump(index_data, f, indent=2, ensure_ascii=False)

    console.print(f"\n[green]✓ Build complete![/green]")
    console.print(f"Generated {len(index_data)} page(s)")
    console.print(f"Output: {output}")


if __name__ == "__main__":
    app()
```

---

### 6. Workflow Automation

**File: `.github/workflows/build-preview.yml`**

```yaml
name: Build and Deploy GitHub Pages

on:
  push:
    branches: [ main ]
    paths:
      - 'workspace/transcripts/**'
      - 'docs/**'
      - 'tools/build_pages.py'
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: "pages"
  cancel-in-progress: false

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4
        with:
          submodules: true

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install uv
        uses: astral-sh/setup-uv@v3

      - name: Install dependencies
        run: |
          uv pip install -e .
          uv pip install jinja2 markdown pyyaml

      - name: Build pages
        run: |
          python tools/build_pages.py

      - name: Setup Pages
        uses: actions/configure-pages@v4

      - name: Upload artifact
        uses: actions/upload-pages-artifact@v3
        with:
          path: './docs'

  deploy:
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    runs-on: ubuntu-latest
    needs: build
    steps:
      - name: Deploy to GitHub Pages
        id: deployment
        uses: actions/deploy-pages@v4
```

---

## Summary

This plan implements a complete **Persona-Driven Content Intelligence** system that:

1. **Configurable Personas** - YAML-based persona definitions, not hardcoded
2. **OpenRouter Integration** - Uses OpenRouter API with configurable models
3. **Unified JSON Output** - Single `summaries-{hash}.json` file per transcript
4. **Tabbed Interface** - HTML pages with persona tabs below embedded video
5. **Copy Utilities** - One-click copying for summaries, transcripts, citations
6. **GitHub Pages** - Automated build and deployment
7. **Modular Package** - Personas system in `src/agents_pub/personas/`

### Next Steps After Implementation

1. Test with existing MCP transcript
2. Add more persona profiles
3. Enhance HTML templates with search functionality
4. Add analytics to track persona usage
5. Create documentation for adding custom personas
