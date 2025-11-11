"""
Pydantic models for type-safe data validation and OpenAI structured output.

This module defines all data structures used in the translation verification pipeline
using Pydantic for automatic validation, serialization, and integration with OpenAI's
structured output feature.
"""

from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from enum import Enum


class FixCategory(str, Enum):
    """Categories of translation fixes."""
    SEMANTIC_ERROR = "semantic_error"
    GRAMMAR_ERROR = "grammar_error"
    DUBBING_COMPATIBILITY = "dubbing_compatibility"
    CULTURAL_ADAPTATION = "cultural_adaptation"
    LANGUAGE_NATURALNESS = "language_naturalness"
    REGISTER_MISMATCH = "register_mismatch"
    OTHER = "other"


class TranslationBlock(BaseModel):
    """Input translation block structure."""
    block_id: int = Field(description="Unique identifier for the translation block")
    original_block: str = Field(description="Original text content")
    translated_block: str = Field(description="Translated text content")


class TranslationFix(BaseModel):
    """A single translation fix proposed by the analyzer."""
    block_id: int = Field(description="Block ID that needs fixing")
    original_block: str = Field(description="Original text for reference")
    translated_block: str = Field(description="Current translation that has issues")
    fix: str = Field(description="Proposed corrected translation")
    reason: str = Field(description="Explanation of why the fix is needed")
    category: FixCategory = Field(description="Category of the issue being fixed")
    
    @field_validator('fix')
    def fix_must_be_different(cls, v, info):
        """Ensure the fix is different from the current translation."""
        if info.data and 'translated_block' in info.data and v == info.data['translated_block']:
            raise ValueError("Fix must be different from the current translation")
        return v


class TranslationAnalysisResponse(BaseModel):
    """
    OpenAI structured output response for translation analysis.
    This is the model that OpenAI will populate directly.
    """
    fixes: List[TranslationFix] = Field(
        default_factory=list,
        description="List of blocks that need correction. Empty if all translations are acceptable."
    )


class CorrectedBlock(BaseModel):
    """A translation block after correction has been applied."""
    block_id: int = Field(description="Unique identifier for the block")
    original_block: str = Field(description="Original text content")
    translated_block: str = Field(description="Final corrected translation")
    original_translation: Optional[str] = Field(
        default=None,
        description="Original translation before fix (if fix was applied)"
    )
    fix_applied: bool = Field(
        default=False,
        description="Whether a fix was applied to this block"
    )
    fix_reason: Optional[str] = Field(
        default=None,
        description="Reason for the fix if applied"
    )
    fix_category: Optional[FixCategory] = Field(
        default=None,
        description="Category of fix if applied"
    )
    quality_status: Literal["acceptable", "fixed"] = Field(
        default="acceptable",
        description="Quality status of the block"
    )
    fix_timestamp: Optional[datetime] = Field(
        default=None,
        description="Timestamp when fix was applied"
    )


class CorrectedTranslationMinimal(BaseModel):
    """Minimal corrected translation output structure."""
    blocks: List[Dict[str, Any]] = Field(
        description="List of blocks with block_id and translated_block only"
    )
    
    @classmethod
    def from_corrected_blocks(cls, corrected_blocks: List[CorrectedBlock]) -> "CorrectedTranslationMinimal":
        """Create minimal output from corrected blocks."""
        blocks = [
            {
                "block_id": block.block_id,
                "translated_block": block.translated_block
            }
            for block in corrected_blocks
        ]
        return cls(blocks=blocks)


class AnalysisStatistics(BaseModel):
    """Statistics from the translation analysis."""
    total_blocks: int = Field(description="Total number of blocks in the document")
    blocks_analyzed: int = Field(description="Number of blocks analyzed")
    fixes_proposed: int = Field(description="Number of fixes proposed")
    blocks_unchanged: int = Field(description="Number of blocks that needed no changes")
    fix_rate_percentage: float = Field(description="Percentage of blocks that needed fixes")
    fix_categories: Dict[FixCategory, int] = Field(
        default_factory=dict,
        description="Count of fixes by category"
    )
    quality_score: Optional[str] = Field(
        default=None,
        description="Overall quality score (star rating)"
    )
    
    def calculate_quality_score(self) -> str:
        """Calculate quality score based on fix rate."""
        if self.fix_rate_percentage <= 5:
            return "⭐⭐⭐⭐⭐"
        elif self.fix_rate_percentage <= 10:
            return "⭐⭐⭐⭐"
        elif self.fix_rate_percentage <= 20:
            return "⭐⭐⭐"
        else:
            return "⭐⭐"


class AnalysisReport(BaseModel):
    """Complete analysis report structure."""
    timestamp: datetime = Field(default_factory=datetime.now)
    model_used: str = Field(description="LLM model used for analysis")
    temperature: float = Field(description="Temperature setting used")
    reasoning_level: str = Field(description="Reasoning level used")
    statistics: AnalysisStatistics = Field(description="Analysis statistics")
    fixes: List[TranslationFix] = Field(
        default_factory=list,
        description="List of all fixes proposed"
    )
    input_file: str = Field(description="Path to input file")
    output_directory: str = Field(description="Directory where results were saved")


class LLMModelConfig(BaseModel):
    """Configuration for LLM model."""
    model_name: str = Field(description="Name of the model to use")
    temperature: float = Field(
        default=1.0,
        description="Sampling temperature",
        ge=0.0,
        le=2.0
    )
    reasoning_level: Optional[Literal["none", "minimal", "low", "medium", "high"]] = Field(
        default=None,
        description="Reasoning level for reasoning models"
    )
    max_retries: int = Field(
        default=3,
        description="Maximum number of retries for API calls"
    )
    timeout: int = Field(
        default=120,
        description="Timeout for API calls in seconds"
    )


class RunConfiguration(BaseModel):
    """Complete configuration for a translation verification run."""
    input_file: str = Field(description="Path to input JSON file")
    output_directory: str = Field(description="Output directory path")
    llm_config: LLMModelConfig = Field(description="LLM model configuration")
    preserve_original_translations: bool = Field(
        default=True,
        description="Whether to preserve original translations in metadata"
    )
    save_prompt: bool = Field(
        default=True,
        description="Whether to save the prompt used for analysis"
    )


class PassAnalysis(BaseModel):
    """Analysis results for a single pass in multi-pass verification."""
    pass_number: int = Field(description="Pass number (1-based)")
    fixes_found: int = Field(description="Number of fixes found in this pass")
    blocks_analyzed: int = Field(description="Number of blocks analyzed")
    fix_categories: Dict[FixCategory, int] = Field(
        default_factory=dict,
        description="Distribution of fixes by category"
    )
    cumulative_fixes: int = Field(description="Total fixes applied up to this pass")
    fix_rate_percentage: float = Field(description="Percentage of blocks fixed in this pass")
    quality_score: str = Field(description="Quality score after this pass")
    early_termination: bool = Field(
        default=False,
        description="Whether this pass triggered early termination"
    )


class MultiPassSummary(BaseModel):
    """Summary of multi-pass verification results."""
    timestamp: datetime = Field(default_factory=datetime.now)
    total_passes_requested: int = Field(description="Number of passes requested")
    passes_executed: int = Field(description="Number of passes actually executed")
    total_fixes_applied: int = Field(description="Total fixes across all passes")
    pass_analyses: List[PassAnalysis] = Field(
        default_factory=list,
        description="Detailed analysis for each pass"
    )
    diminishing_returns: List[int] = Field(
        default_factory=list,
        description="Number of fixes per pass showing diminishing returns"
    )
    quality_progression: List[str] = Field(
        default_factory=list,
        description="Quality scores showing progression"
    )
    early_termination: bool = Field(
        default=False,
        description="Whether early termination occurred"
    )
    termination_reason: Optional[str] = Field(
        default=None,
        description="Reason for early termination if applicable"
    )
    model_used: str = Field(description="LLM model used for analysis")
    temperature: float = Field(description="Temperature setting used")
    reasoning_level: str = Field(description="Reasoning level used")