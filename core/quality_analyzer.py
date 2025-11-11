"""
Translation Quality Analysis Module with Pydantic Structured Output

This module analyzes translation quality using OpenAI's structured output
with Pydantic models for type-safe, validated responses.
"""

from typing import List, Tuple, Dict, Any
from pathlib import Path
from models import (
    TranslationBlock,
    TranslationFix,
    TranslationAnalysisResponse,
    AnalysisStatistics,
    FixCategory
)
from prompts import SYSTEM_PROMPT, get_analysis_prompt
from utils.llm_interface import LLMInterface
from utils.logger import get_logger


class TranslationQualityAnalyzer:
    """
    Analyzes translation quality using structured output with Pydantic models.
    Focuses on selective fixing - only proposes changes for genuine issues.
    """
    
    def __init__(self):
        """Initialize the TranslationQualityAnalyzer."""
        self.logger = get_logger('translation_verification.quality_analyzer')
        self.last_prompt_used = ""
        self.llm_interface = None
    
    def _create_llm_interface(
        self, 
        model_name: str, 
        reasoning_level: str = "medium"
    ) -> LLMInterface:
        """
        Create or update the LLM interface.
        
        Args:
            model_name: Name of the model to use
            reasoning_level: Reasoning level for reasoning models
            
        Returns:
            Configured LLMInterface instance
        """
        reasoning_effort = None
        if reasoning_level != "none":
            # Check if it's a reasoning model
            reasoning_patterns = ["o3", "o4", "gpt-5"]
            if any(pattern in model_name.lower() for pattern in reasoning_patterns):
                reasoning_effort = reasoning_level
        
        return LLMInterface(
            model_name=model_name,
            reasoning_effort=reasoning_effort
        )
    
    def load_integrated_data(self, file_path: str) -> List[TranslationBlock]:
        """
        Load integrated translation data from JSON file.
        
        Args:
            file_path: Path to the integrated JSON file
            
        Returns:
            List of TranslationBlock objects
        """
        import json
        
        self.logger.debug(f"Loading integrated data from: {file_path}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            raw_data = json.load(f)
        
        # Convert raw data to Pydantic models
        blocks = []
        for item in raw_data:
            block = TranslationBlock(
                block_id=item['block_id'],
                original_block=item['original_block'],
                translated_block=item['translated_block']
            )
            blocks.append(block)
        
        self.logger.info(f"Loaded {len(blocks)} translation blocks")
        return blocks
    
    def save_prompt(self, file_path: str) -> None:
        """
        Save the last used prompt to a file.
        
        Args:
            file_path: Path where to save the prompt
        """
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(self.last_prompt_used)
        self.logger.debug(f"Prompt saved to: {file_path}")
    
    def analyze_translation_quality(
        self,
        integrated_data: List[Dict[str, Any]],
        model_name: str = "gpt-5",
        temperature: float = 0.7,
        reasoning_level: str = "medium"
    ) -> Tuple[List[TranslationFix], AnalysisStatistics]:
        """
        Analyze translation quality using structured output.
        
        Args:
            integrated_data: List of dicts with block_id, original_block, translated_block
            model_name: OpenAI model to use
            temperature: Temperature setting (ignored for GPT-5 models)
            reasoning_level: Reasoning level for reasoning models
            
        Returns:
            Tuple of (list of TranslationFix objects, AnalysisStatistics)
        """
        self.logger.info("Starting translation quality analysis")
        self.logger.info(f"Model: {model_name}, Temperature: {temperature}, Reasoning: {reasoning_level}")
        
        # Convert raw data to Pydantic models
        translation_blocks = []
        for item in integrated_data:
            block = TranslationBlock(
                block_id=item['block_id'],
                original_block=item['original_block'],
                translated_block=item['translated_block']
            )
            translation_blocks.append(block)
        
        total_blocks = len(translation_blocks)
        self.logger.info(f"Processing {total_blocks} translation blocks")
        print(f"Processing {total_blocks} translation blocks")
        
        # Create LLM interface
        self.logger.info(f"Initializing {model_name} with reasoning level: {reasoning_level}")
        print(f"Initializing {model_name} with reasoning level: {reasoning_level}")
        llm = self._create_llm_interface(model_name, reasoning_level)
        
        # Build the analysis prompt
        self.logger.info("Building analysis prompt")
        prompt = get_analysis_prompt(translation_blocks)
        self.last_prompt_used = prompt
        
        # Estimate tokens
        estimated_tokens = llm.estimate_tokens(prompt)
        self.logger.debug(f"Prompt length: {len(prompt)} characters, ~{estimated_tokens} tokens")
        
        # Perform structured analysis
        print("Performing translation quality analysis...")
        self.logger.info("Calling LLM for structured translation analysis")
        
        try:
            # Use structured output with Pydantic model
            analysis_response = llm.generate_structured(
                prompt=prompt,
                response_model=TranslationAnalysisResponse,
                system_prompt=SYSTEM_PROMPT,
                temperature=temperature
            )
            
            # Extract fixes from the response
            fixes = analysis_response.fixes
            self.logger.info(f"Analysis complete: {len(fixes)} fixes proposed")
            
        except Exception as e:
            self.logger.error(f"Error during LLM analysis: {str(e)}")
            print(f"Error during analysis: {str(e)}")
            # Return empty results on error
            fixes = []
        
        # Calculate statistics
        fix_rate = (len(fixes) / total_blocks * 100) if total_blocks > 0 else 0
        
        # Count fixes by category
        fix_categories = {}
        for fix in fixes:
            category = fix.category
            if category not in fix_categories:
                fix_categories[category] = 0
            fix_categories[category] += 1
        
        # Create statistics object
        stats = AnalysisStatistics(
            total_blocks=total_blocks,
            blocks_analyzed=total_blocks,
            fixes_proposed=len(fixes),
            blocks_unchanged=total_blocks - len(fixes),
            fix_rate_percentage=fix_rate,
            fix_categories=fix_categories
        )
        stats.quality_score = stats.calculate_quality_score()
        
        # Log results
        print(f"\nAnalysis complete:")
        print(f"  - Blocks analyzed: {total_blocks}")
        print(f"  - Issues found: {len(fixes)}")
        print(f"  - Fix rate: {fix_rate:.1f}%")
        print(f"  - Quality score: {stats.quality_score}")
        
        self.logger.info(f"Analysis completed: {len(fixes)} fixes for {total_blocks} blocks")
        self.logger.info(f"Fix rate: {fix_rate:.1f}%, Quality score: {stats.quality_score}")
        
        return fixes, stats