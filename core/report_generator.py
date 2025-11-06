#!/usr/bin/env python3
"""
Report Generator Module

Generates comprehensive analysis reports in multiple formats.
"""

import json
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime
import textwrap


class ReportGenerator:
    """
    Generates detailed reports of translation quality analysis and fixes applied.
    """
    
    def __init__(self):
        self.report_timestamp = datetime.now()
    
    def generate_markdown_report(
        self,
        integrated_data: List[Dict],
        fixes_applied: List[Dict],
        corrected_data: List[Dict],
        analysis_stats: Dict,
        model_info: Dict
    ) -> str:
        """
        Generate a comprehensive markdown report of the analysis.
        
        Args:
            integrated_data: Original integrated data with block_id, original_block, translated_block
            fixes_applied: List of fixes that were applied
            corrected_data: Final corrected integrated data
            analysis_stats: Statistics from the analysis
            model_info: Information about the model used
        
        Returns:
            Formatted markdown report
        """
        report = []
        
        # Header
        report.append("# Translation Quality Analysis Report")
        report.append("")
        report.append(f"**Generated:** {self.report_timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"**Model:** {model_info.get('model_name', 'Unknown')}")
        report.append(f"**Temperature:** {model_info.get('temperature', 'N/A')}")
        report.append(f"**Reasoning Level:** {model_info.get('reasoning_level', 'medium')}")
        report.append("")
        
        # Executive Summary
        report.append("## Executive Summary")
        report.append("")
        
        total_blocks = analysis_stats.get('total_blocks', len(integrated_data))
        blocks_analyzed = analysis_stats.get('blocks_analyzed', total_blocks)
        fixes_count = len(fixes_applied)
        fix_rate = analysis_stats.get('fix_rate_percentage', 0)
        
        report.append(f"- **Total Blocks:** {total_blocks}")
        report.append(f"- **Blocks Analyzed:** {blocks_analyzed}")
        report.append(f"- **Issues Found:** {fixes_count}")
        report.append(f"- **Fix Rate:** {fix_rate:.1f}%")
        report.append(f"- **Quality Assessment:** {'High' if fix_rate < 10 else 'Medium' if fix_rate < 20 else 'Needs Improvement'}")
        report.append("")
        
        # Analysis Philosophy
        report.append("## Analysis Philosophy")
        report.append("")
        report.append("This analysis follows a **selective fixing philosophy**:")
        report.append("- Only genuine translation issues are flagged for correction")
        report.append("- Minor stylistic preferences are not considered errors")
        report.append("- Professional translations typically require 5-15% fix rate")
        report.append("- Respect for original translator's valid choices")
        report.append("")
        
        # Category Breakdown
        if analysis_stats.get('fix_categories'):
            report.append("## Fix Categories Distribution")
            report.append("")
            report.append("| Category | Count | Percentage |")
            report.append("|----------|-------|------------|")
            
            for category, count in sorted(analysis_stats['fix_categories'].items()):
                percentage = (count / fixes_count * 100) if fixes_count > 0 else 0
                report.append(f"| {self._format_category_name(category)} | {count} | {percentage:.1f}% |")
            report.append("")
        
        # Detailed Fixes
        report.append("## Detailed Fixes Applied")
        report.append("")
        
        if fixes_applied:
            for i, fix in enumerate(fixes_applied, 1):
                report.append(f"### Fix #{i} - Block {fix['block_id']}")
                report.append("")
                
                # Find original and translated text from integrated data
                block = next((b for b in integrated_data 
                             if b['block_id'] == fix['block_id']), None)
                orig_text = block['original_block'] if block else "N/A"
                trans_text = block['translated_block'] if block else "N/A"
                
                report.append("**Original English:**")
                report.append(f"> {orig_text}")
                report.append("")
                report.append("**Initial Translation:**")
                report.append(f"> {trans_text}")
                report.append("")
                report.append("**Corrected Translation:**")
                report.append(f"> {fix['fix']}")
                report.append("")
                report.append("**Reason for Change:**")
                report.append(f"> {fix['reason']}")
                report.append("")
                report.append(f"**Category:** {self._format_category_name(fix.get('category', 'unspecified'))}")
                report.append("")
                report.append("---")
                report.append("")
        else:
            report.append("*No fixes were required. The translation quality is excellent.*")
            report.append("")
        
        # Blocks Deemed Acceptable
        report.append("## Quality Validation")
        report.append("")
        
        unchanged_count = blocks_analyzed - fixes_count
        if unchanged_count > 0:
            report.append(f"### {unchanged_count} Blocks Passed Quality Check")
            report.append("")
            report.append("The following blocks were analyzed and found to be acceptable:")
            report.append("")
            
            # List first 10 acceptable blocks as examples
            acceptable_blocks = []
            for block in integrated_data[:blocks_analyzed]:
                if not any(fix['block_id'] == block['block_id'] for fix in fixes_applied):
                    acceptable_blocks.append(block)
                    if len(acceptable_blocks) >= 10:
                        break
            
            for block in acceptable_blocks:
                report.append(f"- **Block {block['block_id']}:** \"{self._truncate_text(block['translated_block'], 60)}\"")
            
            if unchanged_count > 10:
                report.append(f"- *... and {unchanged_count - 10} more blocks*")
            report.append("")
        
        # Recommendations
        report.append("## Recommendations")
        report.append("")
        
        if fix_rate < 5:
            report.append("✅ **Excellent Quality**: The translation is of professional quality with minimal issues.")
            report.append("- Consider this translation production-ready")
            report.append("- Only minor refinements were needed")
        elif fix_rate < 15:
            report.append("⚠️ **Good Quality**: The translation is generally good with some areas for improvement.")
            report.append("- Review the applied fixes carefully")
            report.append("- Consider a final human review for critical content")
        else:
            report.append("❌ **Needs Review**: The translation has significant issues requiring attention.")
            report.append("- Consider retranslation of problematic sections")
            report.append("- Human review is strongly recommended")
        
        report.append("")
        
        # Footer
        report.append("---")
        report.append("")
        report.append("*This report was generated by the Translation Quality Analyzer*")
        report.append(f"*Analysis performed using {model_info.get('model_name', 'Unknown')} model*")
        
        return "\n".join(report)
    
    def generate_json_report(
        self,
        integrated_data: List[Dict],
        fixes_applied: List[Dict],
        corrected_data: List[Dict],
        analysis_stats: Dict,
        model_info: Dict
    ) -> Dict:
        """
        Generate a structured JSON report of the analysis.
        
        Returns:
            Dictionary containing all analysis data
        """
        report = {
            'metadata': {
                'timestamp': self.report_timestamp.isoformat(),
                'model': model_info.get('model_name', 'Unknown'),
                'temperature': model_info.get('temperature', None),
                'reasoning_level': model_info.get('reasoning_level', 'medium')
            },
            'summary': {
                'total_blocks': analysis_stats.get('total_blocks', len(integrated_data)),
                'blocks_analyzed': analysis_stats.get('blocks_analyzed', len(integrated_data)),
                'fixes_applied': len(fixes_applied),
                'fix_rate_percentage': analysis_stats.get('fix_rate_percentage', 0),
                'quality_score': self._calculate_quality_score(analysis_stats)
            },
            'category_distribution': analysis_stats.get('fix_categories', {}),
            'fixes': fixes_applied,
            'statistics': analysis_stats,
            'quality_assessment': self._generate_quality_assessment(analysis_stats)
        }
        
        return report
    
    def generate_csv_summary(self, fixes_applied: List[Dict]) -> str:
        """
        Generate a CSV summary of fixes for spreadsheet analysis.
        
        Returns:
            CSV formatted string
        """
        csv_lines = []
        
        # Header
        csv_lines.append("Block ID,Original,Initial Translation,Corrected Translation,Reason,Category")
        
        # Data rows
        for fix in fixes_applied:
            # Escape quotes and commas in text fields
            original = self._csv_escape(fix.get('original_block', ''))
            initial = ""  # Would need to be passed in or looked up
            corrected = self._csv_escape(fix.get('fix', ''))
            reason = self._csv_escape(fix.get('reason', ''))
            category = fix.get('category', 'unspecified')
            
            csv_lines.append(f"{fix['block_id']},{original},{initial},{corrected},{reason},{category}")
        
        return "\n".join(csv_lines)
    
    def generate_summary_statistics(self, analysis_stats: Dict) -> str:
        """
        Generate a concise summary of statistics.
        
        Returns:
            Formatted statistics string
        """
        stats = []
        stats.append("ANALYSIS STATISTICS")
        stats.append("=" * 40)
        
        for key, value in analysis_stats.items():
            if isinstance(value, dict):
                stats.append(f"\n{key.replace('_', ' ').title()}:")
                for sub_key, sub_value in value.items():
                    stats.append(f"  {sub_key}: {sub_value}")
            else:
                stats.append(f"{key.replace('_', ' ').title()}: {value}")
        
        return "\n".join(stats)
    
    def save_report(self, report_content: str, output_path: str) -> str:
        """
        Save report to file.
        
        Args:
            report_content: Report content to save
            output_path: Path where to save the report
        
        Returns:
            Path where report was saved
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        return str(output_path)
    
    def save_json_report(self, report_data: Dict, output_path: str) -> str:
        """
        Save JSON report to file.
        
        Args:
            report_data: Report data dictionary
            output_path: Path where to save the report
        
        Returns:
            Path where report was saved
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)
        
        return str(output_path)
    
    # Helper methods
    
    def _format_category_name(self, category: str) -> str:
        """Convert category identifier to human-readable name."""
        category_names = {
            'semantic_error': 'Semantic Error',
            'dubbing_compatibility': 'Dubbing/Lip-Sync',
            'grammar_error': 'Grammar Issue',
            'cultural_adaptation': 'Cultural Adaptation',
            'language_naturalness': 'Language Flow',
            'register_mismatch': 'Register/Tone',
            'other': 'Other',
            'unspecified': 'Unspecified'
        }
        return category_names.get(category, category.replace('_', ' ').title())
    
    def _truncate_text(self, text: str, max_length: int) -> str:
        """Truncate text to specified length with ellipsis."""
        if len(text) <= max_length:
            return text
        return text[:max_length-3] + "..."
    
    def _csv_escape(self, text: str) -> str:
        """Escape text for CSV format."""
        if ',' in text or '"' in text or '\n' in text:
            text = text.replace('"', '""')
            return f'"{text}"'
        return text
    
    def _calculate_quality_score(self, analysis_stats: Dict) -> float:
        """
        Calculate a quality score from 0-100 based on fix rate.
        Lower fix rate = higher quality score.
        """
        fix_rate = analysis_stats.get('fix_rate_percentage', 0)
        
        if fix_rate <= 5:
            return 95.0  # Excellent
        elif fix_rate <= 10:
            return 85.0  # Very Good
        elif fix_rate <= 15:
            return 75.0  # Good
        elif fix_rate <= 20:
            return 65.0  # Acceptable
        else:
            # Linear decrease for higher fix rates
            return max(50.0 - (fix_rate - 20), 0)
    
    def _generate_quality_assessment(self, analysis_stats: Dict) -> Dict:
        """Generate a detailed quality assessment."""
        fix_rate = analysis_stats.get('fix_rate_percentage', 0)
        
        if fix_rate <= 5:
            level = 'excellent'
            description = 'Professional quality translation with minimal issues'
            recommendation = 'Ready for production use'
        elif fix_rate <= 10:
            level = 'very_good'
            description = 'High quality translation with minor improvements needed'
            recommendation = 'Minor review recommended before production'
        elif fix_rate <= 15:
            level = 'good'
            description = 'Good translation with some areas for improvement'
            recommendation = 'Review fixes and consider human validation'
        elif fix_rate <= 20:
            level = 'acceptable'
            description = 'Acceptable translation but needs refinement'
            recommendation = 'Thorough review required'
        else:
            level = 'needs_improvement'
            description = 'Translation has significant issues'
            recommendation = 'Consider retranslation or extensive human review'
        
        return {
            'level': level,
            'description': description,
            'recommendation': recommendation,
            'score': self._calculate_quality_score(analysis_stats)
        }