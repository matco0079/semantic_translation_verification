#!/usr/bin/env python3
"""
Main Translation Quality Analysis Script with Pydantic Structured Output

Analyzes translation quality using OpenAI's structured output with Pydantic models
for type-safe, validated processing throughout the pipeline.
"""

import argparse
import json
import sys
import os
import shutil
from pathlib import Path
from datetime import datetime

from core import TranslationQualityAnalyzer, FixApplicator, ReportGenerator
from models import (
    RunConfiguration, LLMModelConfig, TranslationBlock,
    CorrectedBlock, PassAnalysis, MultiPassSummary
)
from utils.logger import get_logger, log_run_info, log_exception
from typing import List, Dict, Any, Tuple


def prepare_next_pass_input(original_data: List[Dict[str, Any]], 
                            corrected_blocks: List[CorrectedBlock]) -> List[Dict[str, Any]]:
    """
    Prepare input for the next pass by merging original data with corrected translations.
    
    Args:
        original_data: Original integrated data with original and translated blocks
        corrected_blocks: Corrected blocks from the previous pass
        
    Returns:
        Integrated data ready for the next pass
    """
    # Create a mapping of block_id to corrected translation
    corrections_map = {
        block.block_id: block.translated_block
        for block in corrected_blocks
    }
    
    # Create new integrated data with corrected translations
    next_pass_input = []
    for item in original_data:
        next_item = {
            'block_id': item['block_id'],
            'original_block': item['original_block'],
            'translated_block': corrections_map.get(item['block_id'], item['translated_block'])
        }
        next_pass_input.append(next_item)
    
    return next_pass_input


def main():
    """Main entry point for translation quality analysis."""
    
    # Initialize logger
    log_level = os.getenv('LOG_LEVEL', 'INFO')
    logger = get_logger('translation_verification.main', log_level)
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description='Analyze and improve translation quality using Pydantic structured output',
        epilog='Example: python analyze_translation.py --input data/input/sample.json --model gpt-5 --reasoning high'
    )
    parser.add_argument('--input', type=str, required=True,
                       help='Path to integrated JSON file with original and translated blocks (required)')
    parser.add_argument('--model', type=str, default='gpt-4.1-2025-04-14',
                       help='Model to use for analysis')
    parser.add_argument('--temperature', type=float, default=0.7,
                       help='Temperature for model (ignored for GPT-5 models)')
    parser.add_argument('--reasoning', type=str, default='medium',
                       choices=['none', 'minimal', 'low', 'medium', 'high'],
                       help='Reasoning level for analysis')
    parser.add_argument('--output-dir', type=str, default='data/output',
                       help='Directory for output files')
    parser.add_argument('--passes', type=int, default=1,
                       help='Number of verification passes to perform (default: 1, max: 10)')
    
    args = parser.parse_args()
    
    # Validate passes argument
    if args.passes < 1 or args.passes > 10:
        logger = get_logger('translation_verification.main', os.getenv('LOG_LEVEL', 'INFO'))
        logger.error(f"Invalid number of passes: {args.passes}. Must be between 1 and 10.")
        print(f"✗ Error: Number of passes must be between 1 and 10 (got {args.passes})")
        return 1
    
    # Setup output directory
    output_dir = Path(args.output_dir)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Create run directory with simplified structure
    run_dir = output_dir / f"run_{timestamp}"
    run_dir.mkdir(parents=True, exist_ok=True)
    
    # Create configuration using Pydantic models
    llm_config = LLMModelConfig(
        model_name=args.model,
        temperature=args.temperature,
        reasoning_level=args.reasoning
    )
    
    run_config = RunConfiguration(
        input_file=args.input,
        output_directory=str(run_dir),
        llm_config=llm_config
    )
    
    # Log run information
    run_info = {
        'Timestamp': timestamp,
        'Input File': run_config.input_file,
        'Model': llm_config.model_name,
        'Temperature': llm_config.temperature,
        'Reasoning Level': llm_config.reasoning_level,
        'Output Directory': run_config.output_directory,
        'Python Version': sys.version,
        'Working Directory': os.getcwd()
    }
    log_run_info(logger, run_info)
    
    print("=" * 70)
    print("TRANSLATION VERIFICATION MODULE - PYDANTIC STRUCTURED OUTPUT")
    print("=" * 70)
    print(f"Input: {run_config.input_file}")
    print(f"Model: {llm_config.model_name}")
    print(f"Temperature: {llm_config.temperature}")
    print(f"Reasoning Level: {llm_config.reasoning_level}")
    print(f"Passes: {args.passes}")
    print(f"Output: {run_config.output_directory}")
    print("=" * 70)
    
    # Load integrated input data
    input_path = Path(run_config.input_file)
    if not input_path.exists():
        logger.error(f"Input file not found: {run_config.input_file}")
        print(f"✗ Error: Input file not found: {run_config.input_file}")
        print(f"  Available files in data/input/:")
        for f in Path("data/input").glob("*.json"):
            print(f"    - {f.name}")
        return 1
    
    try:
        logger.info(f"Loading input file: {run_config.input_file}")
        with open(run_config.input_file, 'r', encoding='utf-8') as f:
            original_integrated_data = json.load(f)
        logger.info(f"Successfully loaded {len(original_integrated_data)} blocks from input file")
        print(f"✓ Loaded {len(original_integrated_data)} blocks from input file")
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in input file: {run_config.input_file}")
        print(f"✗ Error: Invalid JSON in input file: {e}")
        return 1
    except Exception as e:
        logger.error(f"Failed to load input file: {run_config.input_file}")
        log_exception(logger, e, "Loading input file")
        print(f"✗ Error loading input file: {e}")
        return 1
    
    # Initialize multi-pass tracking
    multi_pass_summary = MultiPassSummary(
        total_passes_requested=args.passes,
        passes_executed=0,
        total_fixes_applied=0,
        model_used=llm_config.model_name,
        temperature=llm_config.temperature,
        reasoning_level=llm_config.reasoning_level
    )
    cumulative_fixes = 0
    current_input = original_integrated_data.copy()
    
    # Multi-pass loop
    for pass_num in range(1, args.passes + 1):
        print(f"\n{'=' * 70}")
        print(f"PASS {pass_num}/{args.passes}")
        print(f"{'=' * 70}")
        
        logger.info(f"Starting Pass {pass_num} of {args.passes}")
        
        # Create pass-specific subdirectory
        pass_dir = run_dir / f"pass_{pass_num}"
        pass_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Created pass directory: {pass_dir}")
        
        # Save the input for this pass (for verification and debugging)
        pass_input_file = pass_dir / 'pass_input.json'
        with open(pass_input_file, 'w', encoding='utf-8') as f:
            json.dump(current_input, f, ensure_ascii=False, indent=2)
        logger.info(f"Pass {pass_num} input saved to {pass_input_file}")
        print(f"✓ Pass {pass_num} input saved to pass_input.json")
        
        # Step 1: Analyze translation quality with structured output
        print(f"\n📊 Pass {pass_num}: Analyzing Translation Quality with Structured Output...")
        print("-" * 40)
        
        logger.info("=" * 60)
        logger.info(f"STEP 1 - PASS {pass_num}: TRANSLATION QUALITY ANALYSIS (PYDANTIC)")
        logger.info("=" * 60)
        
        analyzer = TranslationQualityAnalyzer()
    
        try:
            logger.info(f"Starting analysis with model {llm_config.model_name}")
            logger.debug(f"Analysis parameters: temp={llm_config.temperature}, reasoning={llm_config.reasoning_level}")
            
            # Analyze using structured output - returns Pydantic models
            fixes, analysis_stats = analyzer.analyze_translation_quality(
                integrated_data=current_input,
                model_name=llm_config.model_name,
                temperature=llm_config.temperature,
                reasoning_level=llm_config.reasoning_level
            )
            
            logger.info(f"Pass {pass_num} analysis complete: {len(fixes)} issues found")
            print(f"✓ Pass {pass_num} analysis complete: {len(fixes)} issues found (structured output)")
            
            # Save the prompt used for analysis
            prompt_output = pass_dir / 'PROMPT.txt'
            analyzer.save_prompt(str(prompt_output))
            logger.info(f"Prompt saved to {prompt_output}")
            print(f"✓ Prompt saved")
            
        except Exception as e:
            logger.error(f"Failed during translation quality analysis in pass {pass_num}")
            log_exception(logger, e, f"Translation quality analysis - Pass {pass_num}")
            print(f"✗ Error during analysis in pass {pass_num}: {e}")
            return 1
        
        # Check for early termination
        if len(fixes) == 0:
            logger.info(f"Pass {pass_num}: No fixes found. Triggering early termination.")
            print(f"\n✅ Pass {pass_num}: No issues found - Early termination")
            
            # Create pass analysis for this termination pass
            pass_analysis = PassAnalysis(
                pass_number=pass_num,
                fixes_found=0,
                blocks_analyzed=len(current_input),
                fix_categories={},
                cumulative_fixes=cumulative_fixes,
                fix_rate_percentage=0.0,
                quality_score=analysis_stats.quality_score,
                early_termination=True
            )
            multi_pass_summary.pass_analyses.append(pass_analysis)
            multi_pass_summary.diminishing_returns.append(0)
            multi_pass_summary.quality_progression.append(analysis_stats.quality_score)
            multi_pass_summary.passes_executed = pass_num
            multi_pass_summary.early_termination = True
            multi_pass_summary.termination_reason = "No fixes found in pass"
            break
    
        # Step 2: Apply fixes using Pydantic models
        print(f"\n🔧 Pass {pass_num}: Applying Fixes...")
        print("-" * 40)
        
        logger.info("=" * 60)
        logger.info(f"STEP 2 - PASS {pass_num}: FIX APPLICATION (PYDANTIC)")
        logger.info("=" * 60)
        
        applicator = FixApplicator()
    
        try:
            logger.info(f"Pass {pass_num}: Applying fixes to create corrected translation")
            
            # Apply fixes - returns CorrectedBlock Pydantic models
            corrected_blocks = applicator.apply_fixes(
                integrated_data=current_input,
                fixes=fixes,
                preserve_original=run_config.preserve_original_translations
            )
            
            application_stats = applicator.get_application_stats()
            logger.info(f"Pass {pass_num}: Fixes applied: {application_stats['fixes_applied']} blocks modified")
            
            print(f"✓ Applied {application_stats['fixes_applied']} fixes")
            print(f"✓ {application_stats['blocks_unchanged']} blocks unchanged")
            
            # Update cumulative fixes
            cumulative_fixes += len(fixes)
            
            # Save minimal corrected translation for this pass
            minimal_output = applicator.create_minimal_output(corrected_blocks)
            corrected_output = pass_dir / 'corrected_translation_minimal.json'
            
            with open(corrected_output, 'w', encoding='utf-8') as f:
                json.dump(minimal_output['blocks'], f, ensure_ascii=False, indent=2)
            
            logger.info(f"Pass {pass_num}: Corrected translation saved to {corrected_output}")
            print(f"✓ Corrected translation saved")
            
        except Exception as e:
            logger.error(f"Failed during fix application in pass {pass_num}")
            log_exception(logger, e, f"Fix application - Pass {pass_num}")
            print(f"✗ Error during fix application in pass {pass_num}: {e}")
            return 1
    
        # Step 3: Generate report using Pydantic models
        print(f"\n📝 Pass {pass_num}: Generating Report...")
        print("-" * 40)
        
        logger.info("=" * 60)
        logger.info(f"STEP 3 - PASS {pass_num}: REPORT GENERATION (PYDANTIC)")
        logger.info("=" * 60)
        
        generator = ReportGenerator()
    
        try:
            logger.info(f"Pass {pass_num}: Generating analysis report")
            
            # Generate report - uses Pydantic AnalysisReport model
            report = generator.generate_analysis_report(
                fixes=fixes,
                statistics=analysis_stats,
                model_name=llm_config.model_name,
                temperature=llm_config.temperature,
                reasoning_level=llm_config.reasoning_level,
                input_file=run_config.input_file,
                output_directory=str(pass_dir)
            )
            
            # Save JSON report for this pass
            report_output = pass_dir / 'analysis_report.json'
            generator.save_report(report, str(report_output))
            print(f"✓ Pass {pass_num} analysis report saved")
            
            # Save summary text for this pass
            summary_output = pass_dir / 'summary.txt'
            generator.save_summary_text(report, str(summary_output))
            
        except Exception as e:
            logger.error(f"Failed during report generation in pass {pass_num}")
            log_exception(logger, e, f"Report generation - Pass {pass_num}")
            print(f"✗ Error during report generation in pass {pass_num}: {e}")
            return 1
        
        # Track pass statistics
        pass_analysis = PassAnalysis(
            pass_number=pass_num,
            fixes_found=len(fixes),
            blocks_analyzed=len(current_input),
            fix_categories=analysis_stats.fix_categories,
            cumulative_fixes=cumulative_fixes,
            fix_rate_percentage=analysis_stats.fix_rate_percentage,
            quality_score=analysis_stats.quality_score,
            early_termination=False
        )
        multi_pass_summary.pass_analyses.append(pass_analysis)
        multi_pass_summary.diminishing_returns.append(len(fixes))
        multi_pass_summary.quality_progression.append(analysis_stats.quality_score)
        multi_pass_summary.passes_executed = pass_num
        multi_pass_summary.total_fixes_applied = cumulative_fixes
        
        # Prepare input for next pass (if not the last pass)
        if pass_num < args.passes:
            current_input = prepare_next_pass_input(current_input, corrected_blocks)
            logger.info(f"Prepared input for pass {pass_num + 1}")
    
    # Generate multi-pass summary
    print("\n" + "=" * 70)
    print("MULTI-PASS SUMMARY")
    print("=" * 70)
    
    logger.info("Generating multi-pass summary")
    
    try:
        # Save multi-pass summary
        summary_output = run_dir / 'multi_pass_summary.json'
        with open(summary_output, 'w', encoding='utf-8') as f:
            json.dump(multi_pass_summary.model_dump(), f, ensure_ascii=False, indent=2, default=str)
        logger.info(f"Multi-pass summary saved to {summary_output}")
        
        # Display summary statistics
        print(f"Passes Requested: {multi_pass_summary.total_passes_requested}")
        print(f"Passes Executed: {multi_pass_summary.passes_executed}")
        print(f"Total Fixes Applied: {multi_pass_summary.total_fixes_applied}")
        
        if multi_pass_summary.early_termination:
            print(f"Early Termination: Yes - {multi_pass_summary.termination_reason}")
        else:
            print(f"Early Termination: No")
        
        print(f"\nFixes per Pass: {multi_pass_summary.diminishing_returns}")
        print(f"Quality Progression: {' → '.join(multi_pass_summary.quality_progression)}")
        
        # Copy final corrected translation to root of run directory
        final_pass_dir = run_dir / f"pass_{multi_pass_summary.passes_executed}"
        final_corrected = final_pass_dir / 'corrected_translation_minimal.json'
        if final_corrected.exists():
            final_output = run_dir / 'final_corrected_translation.json'
            shutil.copy2(final_corrected, final_output)
            logger.info(f"Final corrected translation copied to {final_output}")
            print(f"\nFinal corrected translation: {final_output}")
        
    except Exception as e:
        logger.error("Failed to generate multi-pass summary")
        log_exception(logger, e, "Multi-pass summary generation")
        print(f"✗ Error generating multi-pass summary: {e}")
    
    # Final summary
    print("\n" + "=" * 70)
    print("✅ MULTI-PASS ANALYSIS COMPLETE - USING PYDANTIC STRUCTURED OUTPUT")
    print("=" * 70)
    print(f"All outputs saved to: {run_dir}")
    print("\nGenerated structure:")
    for pass_num in range(1, multi_pass_summary.passes_executed + 1):
        print(f"  pass_{pass_num}/")
        print(f"    - analysis_report.json : Pass {pass_num} analysis")
        print(f"    - corrected_translation_minimal.json : Pass {pass_num} corrections")
        print(f"    - PROMPT.txt : Pass {pass_num} prompt")
        print(f"    - summary.txt : Pass {pass_num} summary")
    print(f"\n  multi_pass_summary.json : Overall multi-pass statistics")
    print(f"  final_corrected_translation.json : Final corrected output")
    print("=" * 70)
    
    logger.info("Translation verification completed successfully with Pydantic structured output")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())