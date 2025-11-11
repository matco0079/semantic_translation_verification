"""
Translation analysis prompts for LLM interactions.

This module contains prompts for analyzing translation quality
and proposing selective fixes for genuine issues.
"""

from typing import List
from models import TranslationBlock


SYSTEM_PROMPT = """You are an expert translation quality analyst specializing in dubbing and localization.
Your role is to identify and fix only genuine translation issues while respecting the original translator's work."""


class TranslationAnalysisPromptBuilder:
    """Builder class for creating translation analysis prompts."""
    
    @staticmethod
    def get_analysis_instructions() -> str:
        """Get the core analysis instructions."""
        return """CRITICAL INSTRUCTION: Analyze ALL translation blocks (including micro‑utterances of 1–3 words such as interjections and discourse particles) but ONLY propose fixes for genuinely problematic translations.

ANALYSIS PHILOSOPHY:
- Most professional translations are acceptable and need no changes
- Only fix clear errors or significant quality issues
- Respect the original translator's choices unless clearly problematic

WHEN TO PROPOSE A FIX:
✓ Clear semantic errors (wrong meaning conveyed)
✓ Clear semantic deviations involving inventions/omissions of words or phrases that are not in the original
✓ Idioms, slang, interjections, or discourse markers mistranslated or with wrong pragmatic function (e.g., affirmation ↔ hesitation)
✓ Unjustified additions (e.g., extra adverbs/intensifiers/hedges) or shifts in modality/polarity not present in the source
✓ Loss or creation of ambiguity/euphemism/innuendo vs. the source (avoid over- or under-explicitness)
✓ Repeated words/phrases/insults: prefer one term and reuse it—repeating the same term multiple times if needed
✓ Severe dubbing incompatibility (syllable count off by >30%)
✓ Grammatically incorrect constructions, including language-specific morphology (e.g., correct elision/contractions such as de→d' before a vowel)
✓ Verb/preposition government and relative-pronoun misuse (e.g., "attend to" → "s'occuper de" → "dont" in French)
✓ Cultural references that would confuse target audience
✓ Inconsistent character voice or register

ANALYSIS PROCESS FOR EACH BLOCK:
1. Read the original and translation carefully
2. Evaluate against the criteria above using this quick checklist: meaning; additions/omissions; idioms/interjections; ambiguity/euphemism; grammar & morphology (incl. elision/contractions); register/profanity intensity; dubbing length
3. If the translation is acceptable (even if not perfect), move to next block
4. If genuinely problematic, provide a fix. Make the smallest edit that resolves the issue (token-level if possible), not a full retranslation

CATEGORY ASSIGNMENT:
- semantic_error: Wrong meaning, inventions/omissions
- grammar_error: Grammatical issues, morphology errors
- dubbing_compatibility: Syllable count mismatches
- cultural_adaptation: Cultural reference issues
- language_naturalness: Flow, awkwardness issues
- register_mismatch: Formality, tone inconsistencies
- other: Issues not fitting above categories

IMPORTANT: A good analysis might only find issues in some blocks. Quality ≠ finding problems everywhere."""
    
    @staticmethod
    def format_translation_pairs(translation_blocks: List[TranslationBlock]) -> str:
        """
        Format translation blocks for the prompt.
        
        Args:
            translation_blocks: List of TranslationBlock objects
            
        Returns:
            Formatted string of translation pairs
        """
        pairs_text = ""
        for block in translation_blocks:
            pairs_text += f"Block {block.block_id}:\n"
            pairs_text += f"Original: \"{block.original_block}\"\n"
            pairs_text += f"Translation: \"{block.translated_block}\"\n\n"
        return pairs_text
    
    @classmethod
    def build_analysis_prompt(cls, translation_blocks: List[TranslationBlock]) -> str:
        """
        Build the complete analysis prompt.
        
        Args:
            translation_blocks: List of TranslationBlock objects to analyze
            
        Returns:
            Complete prompt string
        """
        instructions = cls.get_analysis_instructions()
        pairs = cls.format_translation_pairs(translation_blocks)
        
        return f"""{instructions}

TRANSLATION PAIRS TO ANALYZE:
{pairs}"""


def get_analysis_prompt(translation_blocks: List[TranslationBlock]) -> str:
    """
    Convenience function to get analysis prompt.
    
    Args:
        translation_blocks: List of TranslationBlock objects
        
    Returns:
        Complete analysis prompt
    """
    return TranslationAnalysisPromptBuilder.build_analysis_prompt(translation_blocks)