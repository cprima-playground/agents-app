"""
Data models for persona system.

These models represent persona configurations loaded from JSON files,
providing type-safe access to persona settings and generation parameters.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any


@dataclass
class PersonaSummarization:
    """Summarization strategy configuration for a persona."""
    approach: str  # extractive, abstractive, hybrid
    style: str  # bullet_points, narrative, structured, qa
    focus_areas: List[str]
    detail_level: str  # minimal, moderate, comprehensive
    max_length: Optional[int] = None


@dataclass
class PersonaPromptTemplate:
    """Prompt template configuration for LLM interaction."""
    system_prompt: str
    extraction_prompt: str
    synthesis_prompt: str


@dataclass
class PersonaQualityControls:
    """Quality control settings for persona output."""
    require_timestamps: bool = True
    min_facts: Optional[int] = None
    max_hallucination_risk: Optional[str] = None
    validation_rules: List[str] = field(default_factory=list)


@dataclass
class PersonaTaxonomy:
    """Tag generation taxonomy configuration."""
    categories: List[str] = field(default_factory=list)
    max_tags: int = 10
    custom_vocabulary: List[str] = field(default_factory=list)


@dataclass
class PersonaOutput:
    """Output format configuration."""
    include_metadata: bool = True
    include_confidence: bool = False
    format: str = "markdown"  # markdown, json, html


@dataclass
class PersonaConfig:
    """
    Complete persona configuration.

    Represents a single persona's settings including summarization strategy,
    prompts, quality controls, and output preferences.
    """
    id: str
    name: str
    description: str
    enabled: bool
    priority: int
    output_format_version: str
    summarization: PersonaSummarization
    tasks: List[str]
    prompt_template: PersonaPromptTemplate
    quality_controls: Optional[PersonaQualityControls] = None
    taxonomy: Optional[PersonaTaxonomy] = None
    output: Optional[PersonaOutput] = None
    inherit_from: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PersonaConfig':
        """
        Create PersonaConfig from dictionary (loaded from JSON).

        Args:
            data: Dictionary containing persona configuration

        Returns:
            PersonaConfig instance

        Raises:
            KeyError: If required fields are missing
            ValueError: If field values are invalid
        """
        # Parse nested summarization
        summarization_data = data['summarization']
        summarization = PersonaSummarization(
            approach=summarization_data['approach'],
            style=summarization_data['style'],
            focus_areas=summarization_data['focus_areas'],
            detail_level=summarization_data['detail_level'],
            max_length=summarization_data.get('max_length')
        )

        # Parse prompt template
        prompt_data = data['prompt_template']
        prompt_template = PersonaPromptTemplate(
            system_prompt=prompt_data['system_prompt'],
            extraction_prompt=prompt_data['extraction_prompt'],
            synthesis_prompt=prompt_data['synthesis_prompt']
        )

        # Parse optional quality controls
        quality_controls = None
        if 'quality_controls' in data:
            qc_data = data['quality_controls']
            quality_controls = PersonaQualityControls(
                require_timestamps=qc_data.get('require_timestamps', True),
                min_facts=qc_data.get('min_facts'),
                max_hallucination_risk=qc_data.get('max_hallucination_risk'),
                validation_rules=qc_data.get('validation_rules', [])
            )

        # Parse optional taxonomy
        taxonomy = None
        if 'taxonomy' in data:
            tax_data = data['taxonomy']
            taxonomy = PersonaTaxonomy(
                categories=tax_data.get('categories', []),
                max_tags=tax_data.get('max_tags', 10),
                custom_vocabulary=tax_data.get('custom_vocabulary', [])
            )

        # Parse optional output configuration
        output = None
        if 'output' in data:
            out_data = data['output']
            output = PersonaOutput(
                include_metadata=out_data.get('include_metadata', True),
                include_confidence=out_data.get('include_confidence', False),
                format=out_data.get('format', 'markdown')
            )

        return cls(
            id=data['id'],
            name=data['name'],
            description=data['description'],
            enabled=data.get('enabled', True),
            priority=data.get('priority', 100),
            output_format_version=data.get('output_format_version', '0.1'),
            summarization=summarization,
            tasks=data['tasks'],
            prompt_template=prompt_template,
            quality_controls=quality_controls,
            taxonomy=taxonomy,
            output=output,
            inherit_from=data.get('inherit_from')
        )


@dataclass
class PersonaSummary:
    """
    Generated summary for a persona.

    Represents the output of running a persona's summarization on a transcript.
    """
    persona_id: str
    persona_name: str
    summary: str
    generated_at: str
    model_used: str
    icon: Optional[str] = None
    color: Optional[str] = None
    token_count: Optional[int] = None
    confidence_score: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        result = {
            'persona_id': self.persona_id,
            'persona_name': self.persona_name,
            'summary': self.summary,
            'generated_at': self.generated_at,
            'model_used': self.model_used,
        }

        # Add optional fields if present
        if self.icon:
            result['icon'] = self.icon
        if self.color:
            result['color'] = self.color
        if self.token_count is not None:
            result['token_count'] = self.token_count
        if self.confidence_score is not None:
            result['confidence_score'] = self.confidence_score

        return result


@dataclass
class SummaryCollection:
    """
    Collection of persona summaries for a transcript.

    Represents all generated summaries plus metadata about the source transcript.
    """
    video_id: str
    video_title: str
    personas: List[PersonaSummary]
    generated_at: str
    model_used: str
    prompt_version: str
    transcript_hash: str = ""
    video_url: str = ""
    video_duration: str = ""
    pipeline_version: Optional[str] = None
    extraction: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        result = {
            'video_id': self.video_id,
            'video_title': self.video_title,
            'personas': [p.to_dict() for p in self.personas],
            'generated_at': self.generated_at,
            'model_used': self.model_used,
            'prompt_version': self.prompt_version,
        }

        if self.transcript_hash:
            result['transcript_hash'] = self.transcript_hash
        if self.video_url:
            result['video_url'] = self.video_url
        if self.video_duration:
            result['video_duration'] = self.video_duration
        if self.pipeline_version:
            result['pipeline_version'] = self.pipeline_version
        if self.extraction:
            result['extraction'] = self.extraction

        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SummaryCollection':
        """
        Create SummaryCollection from dictionary (loaded from JSON).

        Args:
            data: Dictionary containing summary collection data

        Returns:
            SummaryCollection instance
        """
        personas = [
            PersonaSummary(
                persona_id=p['persona_id'],
                persona_name=p['persona_name'],
                summary=p['summary'],
                generated_at=p['generated_at'],
                model_used=p['model_used'],
                icon=p.get('icon'),
                color=p.get('color'),
                token_count=p.get('token_count'),
                confidence_score=p.get('confidence_score'),
            )
            for p in data['personas']
        ]

        return cls(
            video_id=data['video_id'],
            video_title=data['video_title'],
            personas=personas,
            generated_at=data['generated_at'],
            model_used=data['model_used'],
            prompt_version=data['prompt_version'],
            transcript_hash=data.get('transcript_hash', ''),
            video_url=data.get('video_url', ''),
            video_duration=data.get('video_duration', ''),
            pipeline_version=data.get('pipeline_version'),
            extraction=data.get('extraction'),
        )
