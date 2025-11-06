"""
Translation Quality Analysis Module

This module analyzes translation quality by comparing original and translated content.
It proposes selective fixes only for genuine issues while respecting translator choices.
"""

import json
import os
import re
from typing import List, Dict, Tuple, Any
from utils.llm_interface import LLM
from utils.logger import get_logger, log_llm_response, log_metrics

class TranslationQualityAnalyzer:
    """
    Analyzes translation quality by comparing original and translated content.
    Emphasizes selective fixing - only proposes changes for genuine issues.
    """
    
    # Enhanced prompt emphasizing selective fixing
    ANALYSIS_PROMPT_TEMPLATE = """You are an expert translation quality analyst specializing in dubbing and localization.

CRITICAL INSTRUCTION: Analyze ALL translation blocks (including micro‑utterances of 1–3 words such as interjections and discourse particles) but ONLY propose fixes for genuinely problematic translations.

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

OUTPUT FORMAT (only for blocks needing fixes):
block_id: X, original_block: "original text", Fix: "suggested fix", reason: "brief explanation referencing the relevant criterion"

CRITICAL: Always use proper quotes around ALL fields. Never omit quotes for Fix field.
IMPORTANT: A good analysis might only find issues in some blocks. Quality ≠ finding problems everywhere.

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
    
    def categorize_fix_reason(self, reason: str) -> str:
        """Categorize the fix reason for statistics."""
        reason_lower = reason.lower()
        
        if any(word in reason_lower for word in ['semantic', 'meaning', 'wrong', 'incorrect']):
            return 'semantic_error'
        elif any(word in reason_lower for word in ['syllable', 'lip-sync', 'dubbing', 'timing']):
            return 'dubbing_compatibility'
        elif any(word in reason_lower for word in ['grammar', 'grammatical', 'syntax']):
            return 'grammar_error'
        elif any(word in reason_lower for word in ['cultural', 'localization', 'reference']):
            return 'cultural_adaptation'
        elif any(word in reason_lower for word in ['natural', 'flow', 'awkward', 'fluency']):
            return 'language_naturalness'
        elif any(word in reason_lower for word in ['register', 'formal', 'casual', 'tone']):
            return 'register_mismatch'
        else:
            return 'other'
    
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
    
    def parse_analysis_output(self, analysis_text: str) -> List[Dict]:
        """
        Parse the LLM analysis output into structured format.
        Enhanced with robust parsing to handle malformed LLM outputs.
        Handles both single-line and multiline response formats.
        """
        results = []
        
        # Try to handle multiline format first (each fix on separate lines/blocks)
        # Pattern: block_id: "4" or block_id: 4, followed by other fields
        blocks = re.split(r'\n\s*\n', analysis_text)  # Split by blank lines
        
        for block in blocks:
            block = block.strip()
            if not block or not 'block_id:' in block:
                continue
                
            # Check if this is a single-line format (all fields on one line)
            lines = block.split('\n')
            first_line = lines[0].strip()
            
            # Single-line format: all fields on same line
            if 'block_id:' in first_line and 'Fix:' in first_line and 'reason:' in first_line:
                line = first_line
                try:
                    # Extract block_id - handle both quoted "4" and unquoted 4
                    block_id_match = re.search(r'block_id:\s*"?(\d+)"?', line)
                    if not block_id_match:
                        continue
                    block_id = int(block_id_match.group(1))
                    
                    # Extract original_block - handle both quoted and unquoted
                    original_match = re.search(r'original_block:\s*"([^"]*)"', line)
                    if not original_match:
                        # Fallback: try to extract between original_block: and Fix:
                        fallback_match = re.search(r'original_block:\s*([^,]*),\s*Fix:', line)
                        original_block = fallback_match.group(1).strip(' "') if fallback_match else ""
                    else:
                        original_block = original_match.group(1)
                    
                    # Extract fix - handle malformed quotes
                    fix_match = re.search(r'Fix:\s*"([^"]*)"', line)
                    if not fix_match:
                        # Fallback: check if fix is embedded in reason field
                        # Pattern: Fix: text", reason: "..." or Fix: text, reason: "..."
                        fallback_match = re.search(r'Fix:\s*([^,]+?)(?:"|,)\s*reason:', line)
                        if fallback_match:
                            fix = fallback_match.group(1).strip(' "')
                            # If fix looks like it contains the actual fix from reason
                            if '", reason:' in line and not fix:
                                # Extract text before ", reason:
                                fix_from_reason = re.search(r'Fix:\s*([^"]+)", reason:', line)
                                if fix_from_reason:
                                    fix = fix_from_reason.group(1).strip()
                        else:
                            fix = ""
                    else:
                        fix = fix_match.group(1)
                    
                    # Extract reason - handle various formats
                    reason_match = re.search(r'reason:\s*"([^"]*)"', line)
                    if not reason_match:
                        # Fallback: get everything after reason:
                        reason_fallback = re.search(r'reason:\s*(.+)$', line)
                        reason = reason_fallback.group(1).strip(' "') if reason_fallback else ""
                    else:
                        reason = reason_match.group(1)
                    
                    # Special case: if fix is still empty but reason contains fix-like content
                    if not fix and reason.startswith('"') and '", reason:' in reason:
                        # The fix might be embedded in the reason field
                        embedded_match = re.match(r'"([^"]+)", reason:\s*"?(.+)', reason)
                        if embedded_match:
                            fix = embedded_match.group(1)
                            reason = embedded_match.group(2).strip(' "')
                    
                    # Clean up the reason field if it still contains the fix
                    if fix and fix in reason and '", reason:' in reason:
                        reason = reason.split('", reason:')[-1].strip(' "')
                    
                    # Categorize the fix
                    category = self.categorize_fix_reason(reason)
                    
                    results.append({
                        'block_id': block_id,
                        'original_block': original_block,
                        'fix': fix,
                        'reason': reason,
                        'category': category
                    })
                    
                    # Update statistics
                    if category not in self.analysis_stats['fix_categories']:
                        self.analysis_stats['fix_categories'][category] = 0
                    self.analysis_stats['fix_categories'][category] += 1
                
                except (ValueError, IndexError, AttributeError) as e:
                    # Skip malformed lines
                    self.logger.debug(f"Skipping malformed line: {line[:100]}... Error: {e}")
                    continue
            
            # Multiline format: fields on separate lines or across lines
            else:
                # Combine all lines for this block
                full_block = ' '.join(lines)
                
                try:
                    # Extract block_id - handle both quoted "4" and unquoted 4
                    block_id_match = re.search(r'block_id:\s*"?(\d+)"?', full_block)
                    if not block_id_match:
                        continue
                    block_id = int(block_id_match.group(1))
                    
                    # Extract original_block
                    original_match = re.search(r'original_block:\s*"([^"]*)"', full_block)
                    original_block = original_match.group(1) if original_match else ""
                    
                    # Extract fix
                    fix_match = re.search(r'Fix:\s*"([^"]*)"', full_block)
                    fix = fix_match.group(1) if fix_match else ""
                    
                    # Extract reason
                    reason_match = re.search(r'reason:\s*"([^"]*)"', full_block)
                    reason = reason_match.group(1) if reason_match else ""
                    
                    if fix and reason:  # Only add if we have both fix and reason
                        # Categorize the fix
                        category = self.categorize_fix_reason(reason)
                        
                        results.append({
                            'block_id': block_id,
                            'original_block': original_block,
                            'fix': fix,
                            'reason': reason,
                            'category': category
                        })
                        
                        # Update statistics
                        if category not in self.analysis_stats['fix_categories']:
                            self.analysis_stats['fix_categories'][category] = 0
                        self.analysis_stats['fix_categories'][category] += 1
                
                except Exception as e:
                    self.logger.debug(f"Failed to parse multiline block: {block[:100]}... Error: {e}")
                    continue
        
        self.analysis_stats['fixes_proposed'] = len(results)
        return results
    
    def analyze_translation_quality(
        self, 
        integrated_data: List[Dict],
        model_name: str,
        temperature: float = 0.7,
        reasoning_level: str = "medium"
    ) -> Tuple[List[Dict], Dict]:
        """
        Main function to analyze translation quality with selective fixing philosophy.
        
        Args:
            integrated_data: List of dicts with block_id, original_block, translated_block
            model_name: Model name (gpt-5, gpt-4.1, gpt-5-pro, etc.)
            temperature: Temperature setting (ignored for GPT-5 models)
            reasoning_level: Reasoning level ("none", "minimal", "low", "medium", "high")
        
        Returns:
            Tuple of (fixes_list, analysis_statistics)
        """
        self.logger.info("Starting translation quality analysis")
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
        
        # Perform analysis
        print("Performing translation quality analysis...")
        self.logger.info("Calling LLM for translation quality analysis")
        
        # System prompt
        system_prompt = "You are a translation quality expert. Analyze the translations and provide fixes only for genuine issues."
        
        try:
            # Call LLM - GPT-5 models don't support custom temperature
            if "gpt-5" in model_name.lower():
                analysis_result = llm.chat(
                    prompt,
                    system_input=system_prompt,
                    operation_type="translation_analysis"
                )
            else:
                analysis_result = llm.chat(
                    prompt,
                    system_input=system_prompt,
                    temperature=temperature,
                    operation_type="translation_analysis"
                )
            
            # Response logging is handled internally by llm.chat
            
        except Exception as e:
            self.logger.error(f"Error during LLM analysis: {e}")
            print(f"Error during analysis: {e}")
            return [], self.analysis_stats
        
        # Parse results
        print("Parsing analysis results...")
        self.logger.info("Parsing LLM analysis output")
        all_fixes = self.parse_analysis_output(analysis_result)
        self.logger.info(f"Parsed {len(all_fixes)} fixes from analysis")
        
        # Add translated_block to each fix
        translation_map = {item['block_id']: item['translated_block'] for item in integrated_data}
        for fix in all_fixes:
            if 'translated_block' not in fix or not fix['translated_block']:
                block_id = fix['block_id']
                fix['translated_block'] = translation_map.get(block_id, "")
        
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