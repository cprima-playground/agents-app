"""
LLM client abstractions and prompt management.

This module provides abstractions for working with multiple LLM providers
and managing prompts for persona-based summarization.

Planned functionality:
- Multi-provider support (OpenRouter, Anthropic, OpenAI)
- Provider-agnostic client interface
- Prompt template management
- Token counting and cost tracking
- Rate limiting and retry logic
- Streaming support for long-form generation

TODO:
- Implement LLMProvider abstract base class
- Add OpenRouterProvider (already partially in personas/generator.py)
- Add AnthropicProvider for direct API access
- Add OpenAIProvider for direct API access
- Implement PromptManager for template loading
- Add token counting utilities
- Implement cost estimation
- Add streaming response support
- Implement rate limiting with exponential backoff

Note: Current OpenRouter integration lives in personas/generator.py
      This module will provide a more flexible abstraction layer.
"""

# Future exports will be added here as implementation progresses
__all__ = []
