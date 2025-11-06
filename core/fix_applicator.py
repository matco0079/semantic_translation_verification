#!/usr/bin/env python3
"""
Fix Applicator Module

Programmatically applies translation fixes to create corrected translations.
No LLM calls - pure Python JSON manipulation.
"""

import json
from typing import List, Dict, Any, Tuple, Optional
from pathlib import Path
from datetime import datetime
import copy


class FixApplicator:
    """
    Applies translation fixes programmatically to create corrected translations.
    Preserves original structure and adds metadata about changes.
    """
    
    def __init__(self):
        self.application_stats = {
            'total_blocks': 0,
            'fixes_applied': 0,
            'blocks_unchanged': 0,
            'categories_fixed': {}
        }
    
    def apply_fixes(self, integrated_data: List[Dict], fixes_list: List[Dict], 
                   preserve_original: bool = True) -> List[Dict]:
        """
        Apply fixes to integrated data while preserving unchanged blocks.
        
        Args:
            integrated_data: Integrated JSON with block_id, original_block, translated_block
            fixes_list: List of fixes to apply
            preserve_original: If True, keeps original translation in metadata
        
        Returns:
            Corrected integrated data with fixes applied and metadata
        """
        # Create fixes dictionary indexed by block_id for O(1) lookup
        fixes_dict = {}
        for fix in fixes_list:
            fixes_dict[fix['block_id']] = {
                'fix': fix['fix'],
                'reason': fix['reason'],
                'category': fix.get('category', 'unspecified')
            }
        
        # Create new integrated data with fixes applied
        corrected_data = []
        
        for block in integrated_data:
            block_id = block['block_id']
            
            # Deep copy to avoid modifying original
            corrected_block = copy.deepcopy(block)
            
            if block_id in fixes_dict:
                # Apply fix
                fix_info = fixes_dict[block_id]
                
                if preserve_original:
                    # Store original translation before applying fix
                    corrected_block['original_translation'] = block.get('translated_block', '')
                
                # Apply the fix
                corrected_block['translated_block'] = fix_info['fix']
                
                # Add metadata about the fix
                corrected_block['fix_applied'] = True
                corrected_block['fix_reason'] = fix_info['reason']
                corrected_block['fix_category'] = fix_info['category']
                corrected_block['fix_timestamp'] = datetime.now().isoformat()
                
                # Update statistics
                self.application_stats['fixes_applied'] += 1
                category = fix_info['category']
                if category not in self.application_stats['categories_fixed']:
                    self.application_stats['categories_fixed'][category] = 0
                self.application_stats['categories_fixed'][category] += 1
                
            else:
                # No fix needed - block remains unchanged
                corrected_block['fix_applied'] = False
                corrected_block['quality_status'] = 'acceptable'
                
                self.application_stats['blocks_unchanged'] += 1
            
            corrected_data.append(corrected_block)
        
        self.application_stats['total_blocks'] = len(corrected_data)
        
        return corrected_data
    
    def generate_diff_summary(self, original: List[Dict], corrected: List[Dict]) -> Dict:
        """
        Generate a detailed summary of changes made.
        
        Args:
            original: Original translation
            corrected: Corrected translation with fixes
        
        Returns:
            Dictionary containing diff summary and statistics
        """
        summary = {
            'timestamp': datetime.now().isoformat(),
            'total_blocks': len(original),
            'blocks_modified': 0,
            'blocks_unchanged': 0,
            'changes': [],
            'statistics': {}
        }
        
        # Compare blocks
        for orig_block, corr_block in zip(original, corrected):
            if corr_block.get('fix_applied', False):
                summary['blocks_modified'] += 1
                
                change = {
                    'block_id': orig_block['block_id'],
                    'original': orig_block.get('translated_block', ''),
                    'corrected': corr_block.get('translated_block', ''),
                    'reason': corr_block.get('fix_reason', 'No reason provided'),
                    'category': corr_block.get('fix_category', 'unspecified')
                }
                summary['changes'].append(change)
            else:
                summary['blocks_unchanged'] += 1
        
        # Calculate statistics
        if summary['total_blocks'] > 0:
            summary['statistics']['modification_rate'] = (
                summary['blocks_modified'] / summary['total_blocks'] * 100
            )
        else:
            summary['statistics']['modification_rate'] = 0
        
        # Category breakdown
        category_counts = {}
        for change in summary['changes']:
            cat = change['category']
            if cat not in category_counts:
                category_counts[cat] = 0
            category_counts[cat] += 1
        summary['statistics']['categories'] = category_counts
        
        return summary
    
    def create_minimal_output(self, corrected_data: List[Dict]) -> List[Dict]:
        """
        Create a minimal integrated JSON output preserving the original structure.
        Removes metadata but keeps block_id, original_block, translated_block.
        
        Args:
            corrected_data: Full corrected data with metadata
        
        Returns:
            Minimal integrated JSON structure
        """
        minimal = []
        for block in corrected_data:
            minimal.append({
                'block_id': block['block_id'],
                'original_block': block.get('original_block', ''),
                'translated_block': block['translated_block']
            })
        return minimal
    
    def merge_fixes_from_multiple_analyses(self, *fix_lists: List[Dict]) -> List[Dict]:
        """
        Merge fixes from multiple analysis runs, handling conflicts.
        Later fixes override earlier ones for the same block_id.
        
        Args:
            *fix_lists: Variable number of fix lists to merge
        
        Returns:
            Merged list of fixes with conflicts resolved
        """
        merged_fixes = {}
        
        for fix_list in fix_lists:
            for fix in fix_list:
                block_id = fix['block_id']
                # Later fixes override earlier ones
                merged_fixes[block_id] = fix
        
        return list(merged_fixes.values())
    
    def validate_fixes(self, integrated_data: List[Dict], fixes_list: List[Dict]) -> Tuple[bool, List[str]]:
        """
        Validate that fixes can be applied safely.
        
        Args:
            integrated_data: Integrated data
            fixes_list: Proposed fixes
        
        Returns:
            Tuple of (is_valid, list_of_issues)
        """
        issues = []
        
        # Check for block_id existence
        data_ids = {block['block_id'] for block in integrated_data}
        
        for fix in fixes_list:
            if fix['block_id'] not in data_ids:
                issues.append(f"Block ID {fix['block_id']} not found in data")
            
            if not fix.get('fix'):
                issues.append(f"Empty fix for block ID {fix['block_id']}")
            
            if len(fix.get('fix', '')) > 1000:
                issues.append(f"Fix too long for block ID {fix['block_id']} (>1000 chars)")
        
        # Check for duplicate fixes for same block
        fix_ids = [fix['block_id'] for fix in fixes_list]
        duplicates = set([x for x in fix_ids if fix_ids.count(x) > 1])
        if duplicates:
            issues.append(f"Duplicate fixes for blocks: {duplicates}")
        
        is_valid = len(issues) == 0
        return is_valid, issues
    
    def save_corrected_translation(self, corrected: List[Dict], output_path: str, 
                                  minimal: bool = False) -> str:
        """
        Save corrected translation to file.
        
        Args:
            corrected: Corrected translation data
            output_path: Path to save the file
            minimal: If True, saves minimal format; if False, saves with metadata
        
        Returns:
            Path where file was saved
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        if minimal:
            data_to_save = self.create_minimal_output(corrected)
        else:
            data_to_save = corrected
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data_to_save, f, ensure_ascii=False, indent=2)
        
        return str(output_path)
    
    def generate_fix_report(self) -> str:
        """
        Generate a human-readable report of fix application.
        
        Returns:
            Formatted string report
        """
        report = []
        report.append("=" * 60)
        report.append("FIX APPLICATION REPORT")
        report.append("=" * 60)
        report.append(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        report.append("STATISTICS:")
        report.append(f"  Total blocks: {self.application_stats['total_blocks']}")
        report.append(f"  Fixes applied: {self.application_stats['fixes_applied']}")
        report.append(f"  Blocks unchanged: {self.application_stats['blocks_unchanged']}")
        
        if self.application_stats['total_blocks'] > 0:
            fix_rate = (self.application_stats['fixes_applied'] / 
                       self.application_stats['total_blocks'] * 100)
            report.append(f"  Fix rate: {fix_rate:.1f}%")
        
        if self.application_stats['categories_fixed']:
            report.append("")
            report.append("FIXES BY CATEGORY:")
            for category, count in sorted(self.application_stats['categories_fixed'].items()):
                report.append(f"  {category}: {count}")
        
        report.append("")
        report.append("=" * 60)
        
        return "\n".join(report)