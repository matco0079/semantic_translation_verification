"""
Translation Quality Analysis Module with Structured Output Support

This module analyzes translation quality and proposes selective fixes
using OpenAI's structured output feature for guaranteed JSON responses.
"""

import json
import os
from typing import List, Dict, Tuple, Any
from utils.llm_interface import LLM
from utils.logger import get_logger, log_llm_response, log_metrics

class TranslationQualityAnalyzer:
    """
    Analyzes translation quality by comparing original and translated content.
    Uses OpenAI structured outputs for reliable JSON responses.
    Emphasizes selective fixing - only proposes changes for genuine issues.
    """
    
    # JSON schema for structured output
    TRANSLATION_ANALYSIS_SCHEMA = {
        "type": "json_schema",
        "json_schema": {
            "name": "translation_analysis",
            "schema": {
                "type": "object",
                "properties": {
                    "fixes": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "block_id": {"type": "integer"},
                                "original_block": {"type": "string"},
                                "translated_block": {"type": "string"},
                                "fix": {"type": "string"},
                                "reason": {"type": "string"},
                                "category": {
                                    "type": "string",
                                    "enum": ["semantic_error", "grammar_error", "dubbing_compatibility", 
                                            "cultural_adaptation", "language_naturalness", "register_mismatch", "other"]
                                }
                            },
                            "required": ["block_id", "original_block", "translated_block", "fix", "reason", "category"],
                            "additionalProperties": False
                        }
                    }
                },
                "required": ["fixes"],
                "additionalProperties": False
            },
            "strict": True
        }
    }
    
    # Enhanced prompt emphasizing selective fixing (for structured output)
    ANALYSIS_PROMPT_TEMPLATE = """You are an expert translation quality analyst specializing in dubbing and localization.

CRITICAL INSTRUCTION: Analyze ALL translation blocks but ONLY propose fixes for genuinely problematic translations.

ANALYSIS PHILOSOPHY:
- Most professional translations are acceptable and need no changes
- Only fix clear errors or significant quality issues
- Respect the original translator's choices unless clearly problematic

WHEN TO PROPOSE A FIX:
✓ Clear semantic errors (wrong meaning conveyed)
✓ Clear semantic deviations involving inventions/omissions of words or phrases
✓ Idioms, slang, interjections mistranslated or with wrong pragmatic function
✓ Unjustified additions or shifts in modality/polarity
✓ Loss or creation of ambiguity/euphemism/innuendo
✓ Repeated words/phrases/insults: prefer one term and reuse it
✓ Severe dubbing incompatibility (syllable count off by >30%)
✓ Grammatically incorrect constructions
✓ Cultural references that would confuse target audience
✓ Inconsistent character voice or register

ANALYSIS PROCESS:
1. Evaluate each block against the criteria
2. If acceptable (even if not perfect), skip it (don't include in fixes array)
3. If genuinely problematic, add to fixes array with minimal edit

CATEGORY ASSIGNMENT:
- semantic_error: Wrong meaning, inventions/omissions
- grammar_error: Grammatical issues, morphology errors
- dubbing_compatibility: Syllable count mismatches
- cultural_adaptation: Cultural reference issues
- language_naturalness: Flow, awkwardness issues
- register_mismatch: Formality, tone inconsistencies
- other: Issues not fitting above categories

RETURN: A JSON object with a "fixes" array containing only blocks that need correction.
Each fix must include the exact translated_block text from the input.

TRANSLATION PAIRS TO ANALYZE:
{translation_pairs}"""
    
    def __init__(self):
        """Initialize the TranslationQualityAnalyzer."""
        self.logger = get_logger('translation_verification.quality_analyzer')
        self.analysis_stats = {
            'total_blocks_analyzed': 0,
            'fixes_proposed': 0,
            'fix_categories': {}
        }
        self.last_prompt_used = ""
    
    def is_reasoning_model(self, model_name: str) -> bool:
        """Check if the model is a reasoning model."""
        reasoning_patterns = ["o3", "o4", "gpt-5"]
        return any(pattern in model_name.lower() for pattern in reasoning_patterns)
    
    def load_json_data(self, file_path: str) -> Any:
        """Load JSON data from file."""
        try:
            self.logger.debug(f"Loading JSON file: {file_path}")
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.logger.debug(f"Successfully loaded {len(data) if isinstance(data, list) else 'data'} from {file_path}")
            return data
        except FileNotFoundError:
            self.logger.error(f"File not found: {file_path}")
            raise FileNotFoundError(f"Could not find file: {file_path}")
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON in file {file_path}: {e}")
            raise ValueError(f"Invalid JSON in file {file_path}: {e}")
    
    def save_json_data(self, data: Any, file_path: str) -> None:
        """Save data to JSON file."""
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def save_prompt(self, file_path: str) -> None:
        """Save the last used prompt to a file."""
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(self.last_prompt_used)
    
    def create_llm_interface(self, model_name: str, temperature: float, reasoning_level: str) -> LLM:
        """
        Create OpenAI LLM interface.
        """
        # Set reasoning effort for reasoning models
        reasoning_effort = None
        if self.is_reasoning_model(model_name) and reasoning_level != "none":
            reasoning_effort = reasoning_level
        
        return LLM(
            model_name=model_name,
            reasoning_effort=reasoning_effort
        )
    
    def create_analysis_prompt(self, integrated_data: List[Dict]) -> str:
        """
        Create a comprehensive prompt for translation quality analysis.
        """
        # Create block pairs for analysis directly from integrated data
        block_pairs = []
        
        for item in integrated_data:
            block_pairs.append({
                'block_id': item['block_id'],
                'original': item['original_block'],
                'translated': item['translated_block']
            })
        
        # Format translation pairs
        pairs_text = ""
        for pair in block_pairs:
            pairs_text += f"Block {pair['block_id']}:\n"
            pairs_text += f"Original: \"{pair['original']}\"\n"
            pairs_text += f"Translation: \"{pair['translated']}\"\n\n"
        
        # Update statistics
        self.analysis_stats['total_blocks_analyzed'] = len(block_pairs)
        
        return self.ANALYSIS_PROMPT_TEMPLATE.format(translation_pairs=pairs_text)
    
    def parse_structured_output(self, json_response: str, integrated_data: List[Dict]) -> List[Dict]:
        """
        Parse the structured JSON output from LLM.
        Add translated_block from original data to each fix.
        """
        try:
            response_data = json.loads(json_response)
            fixes = response_data.get('fixes', [])
            
            # Create a mapping of block_id to translated_block
            translation_map = {item['block_id']: item['translated_block'] for item in integrated_data}
            
            # Ensure each fix has the translated_block field
            for fix in fixes:
                if 'translated_block' not in fix or not fix['translated_block']:
                    block_id = fix['block_id']
                    fix['translated_block'] = translation_map.get(block_id, "")
                
                # Update statistics
                category = fix.get('category', 'other')
                if category not in self.analysis_stats['fix_categories']:
                    self.analysis_stats['fix_categories'][category] = 0
                self.analysis_stats['fix_categories'][category] += 1
            
            self.analysis_stats['fixes_proposed'] = len(fixes)
            return fixes
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON response: {e}")
            self.logger.error(f"Response: {json_response[:500]}...")
            return []
    
    def analyze_translation_quality(
        self, 
        integrated_data: List[Dict],
        model_name: str,
        temperature: float = 0.7,
        reasoning_level: str = "medium"
    ) -> Tuple[List[Dict], Dict]:
        """
        Main function to analyze translation quality using structured outputs.
        
        Args:
            integrated_data: List of dicts with block_id, original_block, translated_block
            model_name: Model name (gpt-5, gpt-5-pro, etc.)
            temperature: Temperature setting (ignored for GPT-5 models)
            reasoning_level: Reasoning level ("none", "minimal", "low", "medium", "high")
        
        Returns:
            Tuple of (fixes_list, analysis_statistics)
        """
        self.logger.info("Starting translation quality analysis with structured outputs")
        self.logger.info(f"Model: {model_name}, Temperature: {temperature}, Reasoning: {reasoning_level}")
        
        print(f"Processing integrated data...")
        
        self.logger.info(f"Processing {len(integrated_data)} integrated blocks")
        print(f"Processing {len(integrated_data)} integrated blocks")
        
        # Create LLM interface
        print(f"Initializing {model_name} with reasoning level: {reasoning_level}")
        self.logger.info(f"Creating LLM interface for {model_name}")
        llm = self.create_llm_interface(model_name, temperature, reasoning_level)
        
        # Create analysis prompt for all blocks
        print(f"Analyzing all {len(integrated_data)} blocks...")
        self.logger.info(f"Creating analysis prompt for {len(integrated_data)} blocks")
        prompt = self.create_analysis_prompt(integrated_data)
        self.last_prompt_used = prompt
        
        # Estimate token count (rough estimate)
        estimated_tokens = len(prompt) // 4
        self.logger.debug(f"Prompt length: {len(prompt)} characters, estimated ~{estimated_tokens} tokens")
        
        # Perform analysis with structured output
        print("Performing translation quality analysis with structured output...")
        self.logger.info("Calling LLM with structured output format")
        
        # System prompt
        system_prompt = "You are a translation quality expert. Return your analysis in the specified JSON format."
        
        try:
            # Call LLM with structured output format
            analysis_result = llm.chat(
                prompt,
                system_input=system_prompt,
                temperature=temperature,
                operation_type="translation_analysis",
                response_format=self.TRANSLATION_ANALYSIS_SCHEMA
            )
            
            # Response logging is handled internally by llm.chat
            
        except Exception as e:
            self.logger.error(f"Error during LLM analysis: {e}")
            print(f"Error during analysis: {e}")
            return [], self.analysis_stats
        
        # Parse structured JSON results
        print("Parsing analysis results...")
        self.logger.info("Parsing structured JSON output")
        all_fixes = self.parse_structured_output(analysis_result, integrated_data)
        self.logger.info(f"Parsed {len(all_fixes)} fixes from analysis")
        
        # Calculate fix rate
        total_analyzed = len(integrated_data)
        fix_rate = (len(all_fixes) / total_analyzed * 100) if total_analyzed > 0 else 0
        
        self.analysis_stats['fix_rate_percentage'] = fix_rate
        self.analysis_stats['total_blocks'] = len(integrated_data)
        self.analysis_stats['blocks_analyzed'] = total_analyzed
        
        # Log final metrics
        log_metrics(self.logger, self.analysis_stats, "INFO")
        
        print(f"\nAnalysis complete:")
        print(f"  - Blocks analyzed: {total_analyzed}")
        print(f"  - Issues found: {len(all_fixes)}")
        print(f"  - Fix rate: {fix_rate:.1f}%")
        
        self.logger.info(f"Analysis completed successfully: {len(all_fixes)} fixes for {total_analyzed} blocks")
        
        return all_fixes, self.analysis_stats