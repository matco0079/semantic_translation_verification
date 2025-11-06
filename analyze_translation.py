#!/usr/bin/env python3
"""
Main Translation Quality Analysis Script

Analyzes and improves translation quality using LLM-based analysis.
Input: Integrated JSON with original and translated blocks
Output: Simplified analysis report and corrected translations
"""

import argparse
import json
import sys
import os
from pathlib import Path
from datetime import datetime

from core import TranslationQualityAnalyzer, FixApplicator, ReportGenerator
from utils.logger import get_logger, log_run_info, log_exception, log_metrics


def main():
    """Main entry point for translation quality analysis."""
    
    # Initialize logger
    log_level = os.getenv('LOG_LEVEL', 'INFO')
    logger = get_logger('translation_verification.main', log_level)
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description='Analyze and improve translation quality',
        epilog='Example: python analyze_translation.py --input data/input/gpt-4.1_semantic_translation.json --model gpt-5 --reasoning high'
    )
    parser.add_argument('--input', type=str, required=True,
                       help='Path to integrated JSON file with original and translated blocks (required)')
    parser.add_argument('--model', type=str, default='gpt-4.1-2025-04-14',
                       help='Model to use for analysis')
    parser.add_argument('--temperature', type=float, default=0.7,
                       help='Temperature for model')
    parser.add_argument('--reasoning', type=str, default='medium',
                       choices=['none', 'minimal', 'low', 'medium', 'high'],
                       help='Reasoning level for analysis')
    parser.add_argument('--output-dir', type=str, default='data/output',
                       help='Directory for output files')
    
    args = parser.parse_args()
    
    # Setup output directory
    output_dir = Path(args.output_dir)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Create run directory with simplified structure
    run_dir = output_dir / f"run_{timestamp}"
    run_dir.mkdir(parents=True, exist_ok=True)
    
    # Log run information
    run_info = {
        'Timestamp': timestamp,
        'Input File': args.input,
        'Model': args.model,
        'Temperature': args.temperature,
        'Reasoning Level': args.reasoning,
        'Output Directory': str(run_dir),
        'Python Version': sys.version,
        'Working Directory': os.getcwd()
    }
    log_run_info(logger, run_info)
    
    print("=" * 70)
    print("TRANSLATION VERIFICATION MODULE")
    print("=" * 70)
    print(f"Input: {args.input}")
    print(f"Model: {args.model}")
    print(f"Temperature: {args.temperature}")
    print(f"Reasoning Level: {args.reasoning}")
    print(f"Output: {run_dir}")
    print("=" * 70)
    
    # Load integrated input data
    input_path = Path(args.input)
    if not input_path.exists():
        logger.error(f"Input file not found: {args.input}")
        print(f"✗ Error: Input file not found: {args.input}")
        print(f"  Available files in data/input/:")
        for f in Path("data/input").glob("*.json"):
            print(f"    - {f.name}")
        return 1
    
    try:
        logger.info(f"Loading input file: {args.input}")
        with open(args.input, 'r', encoding='utf-8') as f:
            integrated_data = json.load(f)
        logger.info(f"Successfully loaded {len(integrated_data)} blocks from input file")
        print(f"✓ Loaded {len(integrated_data)} blocks from input file")
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in input file: {args.input}")
        print(f"✗ Error: Invalid JSON in input file: {e}")
        return 1
    except Exception as e:
        logger.error(f"Failed to load input file: {args.input}")
        log_exception(logger, e, "Loading input file")
        print(f"✗ Error loading input file: {e}")
        return 1
    
    # Log that we're processing integrated data directly
    logger.info(f"Processing {len(integrated_data)} integrated blocks directly")
    
    # Step 1: Analyze translation quality
    print("\n📊 Analyzing Translation Quality...")
    print("-" * 40)
    
    logger.info("=" * 60)
    logger.info("STEP 1: TRANSLATION QUALITY ANALYSIS")
    logger.info("=" * 60)
    
    analyzer = TranslationQualityAnalyzer()
    
    try:
        logger.info(f"Starting analysis with model {args.model}")
        logger.debug(f"Analysis parameters: temp={args.temperature}, reasoning={args.reasoning}")
        
        fixes, analysis_stats = analyzer.analyze_translation_quality(
            integrated_data=integrated_data,
            model_name=args.model,
            temperature=args.temperature,
            reasoning_level=args.reasoning
        )
        
        logger.info(f"Analysis complete: {len(fixes)} issues found")
        log_metrics(logger, analysis_stats, "INFO")
        
        # Log detailed fixes if in debug mode
        if log_level == 'DEBUG':
            for i, fix in enumerate(fixes, 1):
                logger.debug(f"Fix {i}: Block {fix.get('block_id', 'unknown')} - {fix.get('issue_type', 'unknown')}")
        
        print(f"✓ Analysis complete: {len(fixes)} issues found")
        
        # Save the prompt used for analysis
        prompt_output = run_dir / 'PROMPT.txt'
        analyzer.save_prompt(str(prompt_output))
        logger.info(f"Prompt saved to {prompt_output}")
        print(f"✓ Prompt saved")
        
    except Exception as e:
        logger.error("Failed during translation quality analysis")
        log_exception(logger, e, "Translation quality analysis")
        print(f"✗ Error during analysis: {e}")
        return 1
    
    # Step 2: Apply fixes and generate corrected translation
    print("\n🔧 Applying Fixes...")
    print("-" * 40)
    
    logger.info("=" * 60)
    logger.info("STEP 2: APPLYING FIXES")
    logger.info("=" * 60)
    
    applicator = FixApplicator()
    
    try:
        logger.info(f"Applying {len(fixes)} fixes to translation")
        
        # Apply fixes to create corrected integrated data
        corrected_data = applicator.apply_fixes(
            integrated_data, 
            fixes,
            preserve_original=False  # We only want the minimal version
        )
        
        logger.info(f"Fixes applied successfully to {len(corrected_data)} blocks")
        
        # Create minimal output (without metadata)
        corrected_minimal = applicator.create_minimal_output(corrected_data)
        
        # Save corrected translation (minimal version only)
        corrected_output = run_dir / 'corrected_translation_minimal.json'
        with open(corrected_output, 'w', encoding='utf-8') as f:
            json.dump(corrected_minimal, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Corrected translation saved to {corrected_output}")
        print(f"✓ Corrected translation saved")
        
    except Exception as e:
        logger.error("Failed to apply fixes")
        log_exception(logger, e, "Applying fixes")
        print(f"✗ Error applying fixes: {e}")
        return 1
    
    # Step 3: Generate analysis report
    print("\n📝 Generating Report...")
    print("-" * 40)
    
    logger.info("=" * 60)
    logger.info("STEP 3: GENERATING REPORT")
    logger.info("=" * 60)
    
    reporter = ReportGenerator()
    
    try:
        logger.info("Generating analysis report")
        model_info = {
            'model_name': args.model,
            'temperature': args.temperature,
            'reasoning_level': args.reasoning
        }
        
        # Generate simplified JSON report
        json_report = reporter.generate_json_report(
            integrated_data=integrated_data,
            fixes_applied=fixes,
            corrected_data=corrected_data,
            analysis_stats=analysis_stats,
            model_info=model_info
        )
        
        # Save analysis report
        report_output = run_dir / 'analysis_report.json'
        with open(report_output, 'w', encoding='utf-8') as f:
            json.dump(json_report, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Analysis report saved to {report_output}")
        print(f"✓ Analysis report saved")
        
    except Exception as e:
        logger.error("Failed to generate report")
        log_exception(logger, e, "Generating report")
        print(f"✗ Error generating report: {e}")
        return 1
    
    # Final summary
    logger.info("=" * 60)
    logger.info("ANALYSIS COMPLETE")
    logger.info("=" * 60)
    
    summary_metrics = {
        'Total Blocks': analysis_stats.get('total_blocks', 0),
        'Issues Found': len(fixes),
        'Fix Rate': f"{analysis_stats.get('fix_rate_percentage', 0):.1f}%",
        'Output Directory': str(run_dir)
    }
    
    log_metrics(logger, summary_metrics, "INFO")
    
    print("\n" + "=" * 70)
    print("✅ ANALYSIS COMPLETE")
    print("=" * 70)
    print(f"Output directory: {run_dir}")
    print(f"\nFiles generated:")
    print(f"  • analysis_report.json - Complete analysis results")
    print(f"  • corrected_translation_minimal.json - Corrected translations")
    print(f"  • PROMPT.txt - LLM prompt used for analysis")
    print(f"\nSummary:")
    print(f"  • Total blocks: {analysis_stats.get('total_blocks', 0)}")
    print(f"  • Issues found: {len(fixes)}")
    print(f"  • Fix rate: {analysis_stats.get('fix_rate_percentage', 0):.1f}%")
    
    quality_score = 100 - analysis_stats.get('fix_rate_percentage', 0)
    if quality_score >= 90:
        print(f"  • Quality: ⭐⭐⭐⭐⭐ Excellent ({quality_score:.0f}/100)")
    elif quality_score >= 80:
        print(f"  • Quality: ⭐⭐⭐⭐ Very Good ({quality_score:.0f}/100)")
    elif quality_score >= 70:
        print(f"  • Quality: ⭐⭐⭐ Good ({quality_score:.0f}/100)")
    else:
        print(f"  • Quality: ⭐⭐ Needs Improvement ({quality_score:.0f}/100)")
    
    print("=" * 70)
    
    logger.info(f"Run completed successfully. Quality score: {quality_score:.0f}/100")
    logger.info("=" * 80)
    
    return 0


if __name__ == "__main__":
    exit(main())