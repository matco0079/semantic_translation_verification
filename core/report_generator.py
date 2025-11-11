"""
Report Generator Module with Pydantic Support

Generates comprehensive analysis reports using Pydantic models for structure and validation.
"""

import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path
from models import (
    TranslationFix,
    AnalysisStatistics,
    AnalysisReport,
    CorrectedBlock,
    FixCategory
)
from utils.logger import get_logger


class ReportGenerator:
    """
    Generates analysis reports using Pydantic models for type-safe, validated output.
    """
    
    def __init__(self):
        """Initialize the ReportGenerator."""
        self.logger = get_logger('translation_verification.report_generator')
    
    def generate_analysis_report(
        self,
        fixes: List[TranslationFix],
        statistics: AnalysisStatistics,
        model_name: str,
        temperature: float,
        reasoning_level: str,
        input_file: str,
        output_directory: str
    ) -> AnalysisReport:
        """
        Generate a comprehensive analysis report using Pydantic models.
        
        Args:
            fixes: List of TranslationFix objects
            statistics: AnalysisStatistics object
            model_name: Model used for analysis
            temperature: Temperature setting used
            reasoning_level: Reasoning level used
            input_file: Path to input file
            output_directory: Directory where results are saved
            
        Returns:
            AnalysisReport object
        """
        self.logger.info("Generating analysis report")
        
        # Create the report using Pydantic model
        report = AnalysisReport(
            timestamp=datetime.now(),
            model_used=model_name,
            temperature=temperature,
            reasoning_level=reasoning_level,
            statistics=statistics,
            fixes=fixes,
            input_file=input_file,
            output_directory=output_directory
        )
        
        self.logger.info(f"Report generated with {len(fixes)} fixes")
        
        return report
    
    def save_report(self, report: AnalysisReport, file_path: str) -> None:
        """
        Save the analysis report to a JSON file.
        
        Args:
            report: AnalysisReport object to save
            file_path: Path where to save the report
        """
        # Convert to dict with proper serialization
        report_dict = json.loads(report.model_dump_json())
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(report_dict, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"Analysis report saved to: {file_path}")
    
    def generate_summary_text(self, report: AnalysisReport) -> str:
        """
        Generate a human-readable summary of the analysis.
        
        Args:
            report: AnalysisReport object
            
        Returns:
            Formatted text summary
        """
        stats = report.statistics
        
        summary_lines = [
            "=" * 70,
            "TRANSLATION QUALITY ANALYSIS REPORT",
            "=" * 70,
            f"Timestamp: {report.timestamp.strftime('%Y-%m-%d %H:%M:%S')}",
            f"Model: {report.model_used}",
            f"Temperature: {report.temperature}",
            f"Reasoning Level: {report.reasoning_level}",
            "",
            "STATISTICS:",
            f"  Total Blocks: {stats.total_blocks}",
            f"  Blocks Analyzed: {stats.blocks_analyzed}",
            f"  Fixes Proposed: {stats.fixes_proposed}",
            f"  Blocks Unchanged: {stats.blocks_unchanged}",
            f"  Fix Rate: {stats.fix_rate_percentage:.1f}%",
            f"  Quality Score: {stats.quality_score}",
            ""
        ]
        
        if stats.fix_categories:
            summary_lines.append("FIXES BY CATEGORY:")
            for category, count in stats.fix_categories.items():
                category_name = category.value if hasattr(category, 'value') else str(category)
                summary_lines.append(f"  {category_name}: {count}")
            summary_lines.append("")
        
        if report.fixes:
            summary_lines.append(f"SAMPLE FIXES (showing first 5 of {len(report.fixes)}):")
            for fix in report.fixes[:5]:
                summary_lines.extend([
                    f"  Block {fix.block_id}:",
                    f"    Original: {fix.original_block[:50]}..." if len(fix.original_block) > 50 else f"    Original: {fix.original_block}",
                    f"    Current: {fix.translated_block[:50]}..." if len(fix.translated_block) > 50 else f"    Current: {fix.translated_block}",
                    f"    Fixed: {fix.fix[:50]}..." if len(fix.fix) > 50 else f"    Fixed: {fix.fix}",
                    f"    Reason: {fix.reason}",
                    f"    Category: {fix.category.value}",
                    ""
                ])
        
        summary_lines.extend([
            "=" * 70,
            f"Report saved to: {report.output_directory}",
            "=" * 70
        ])
        
        return "\n".join(summary_lines)
    
    def save_summary_text(self, report: AnalysisReport, file_path: str) -> None:
        """
        Save a text summary of the report.
        
        Args:
            report: AnalysisReport object
            file_path: Path where to save the summary
        """
        summary = self.generate_summary_text(report)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(summary)
        
        self.logger.info(f"Text summary saved to: {file_path}")
    
    def generate_metrics_json(self, report: AnalysisReport) -> Dict[str, Any]:
        """
        Generate a metrics-only JSON for quick reference.
        
        Args:
            report: AnalysisReport object
            
        Returns:
            Dictionary with key metrics
        """
        return {
            "timestamp": report.timestamp.isoformat(),
            "model": report.model_used,
            "total_blocks": report.statistics.total_blocks,
            "fixes_proposed": report.statistics.fixes_proposed,
            "fix_rate": report.statistics.fix_rate_percentage,
            "quality_score": report.statistics.quality_score,
            "categories": {
                k.value if hasattr(k, 'value') else str(k): v 
                for k, v in report.statistics.fix_categories.items()
            }
        }