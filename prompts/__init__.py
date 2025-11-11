"""
Prompts module for translation verification.

This module contains all prompts used for LLM interactions,
separated from the main code for better maintainability.
"""

from .translation_analysis import (
    SYSTEM_PROMPT,
    get_analysis_prompt,
    TranslationAnalysisPromptBuilder
)

__all__ = [
    'SYSTEM_PROMPT',
    'get_analysis_prompt',
    'TranslationAnalysisPromptBuilder'
]