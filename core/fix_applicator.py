"""
Fix Applicator Module with Pydantic Support

Applies translation fixes using Pydantic models for type-safe data handling.
"""

from typing import List, Dict, Any
from datetime import datetime
from models import (
    TranslationBlock,
    TranslationFix,
    CorrectedBlock,
    CorrectedTranslationMinimal,
    FixCategory
)
from utils.logger import get_logger


class FixApplicator:
    """
    Applies translation fixes using Pydantic models for type safety.
    Creates corrected translations with full metadata tracking.
    """
    
    def __init__(self):
        """Initialize the FixApplicator."""
        self.logger = get_logger('translation_verification.fix_applicator')
        self.application_stats = {
            'total_blocks': 0,
            'fixes_applied': 0,
            'blocks_unchanged': 0,
            'categories_fixed': {}
        }
    
    def apply_fixes(
        self,
        integrated_data: List[Dict[str, Any]],
        fixes: List[TranslationFix],
        preserve_original: bool = True
    ) -> List[CorrectedBlock]:
        """
        Apply fixes to translation blocks using Pydantic models.
        
        Args:
            integrated_data: Original integrated data (list of dicts)
            fixes: List of TranslationFix objects to apply
            preserve_original: Whether to preserve original translations in metadata
            
        Returns:
            List of CorrectedBlock objects with fixes applied
        """
        self.logger.info(f"Applying {len(fixes)} fixes to {len(integrated_data)} blocks")
        
        # Create a mapping of block_id to fixes for efficient lookup
        fixes_map = {fix.block_id: fix for fix in fixes}
        
        # Process each block
        corrected_blocks = []
        fixes_applied = 0
        blocks_unchanged = 0
        categories_fixed = {}
        
        for item in integrated_data:
            block_id = item['block_id']
            
            if block_id in fixes_map:
                # Apply fix
                fix = fixes_map[block_id]
                
                corrected_block = CorrectedBlock(
                    block_id=block_id,
                    original_block=item['original_block'],
                    translated_block=fix.fix,  # Use the fixed translation
                    original_translation=item['translated_block'] if preserve_original else None,
                    fix_applied=True,
                    fix_reason=fix.reason,
                    fix_category=fix.category,
                    quality_status="fixed",
                    fix_timestamp=datetime.now()
                )
                
                fixes_applied += 1
                
                # Track category
                category = fix.category
                if category not in categories_fixed:
                    categories_fixed[category] = 0
                categories_fixed[category] += 1
                
                self.logger.debug(f"Applied fix to block {block_id}: {fix.category}")
                
            else:
                # No fix needed
                corrected_block = CorrectedBlock(
                    block_id=block_id,
                    original_block=item['original_block'],
                    translated_block=item['translated_block'],
                    original_translation=None,
                    fix_applied=False,
                    fix_reason=None,
                    fix_category=None,
                    quality_status="acceptable",
                    fix_timestamp=None
                )
                
                blocks_unchanged += 1
            
            corrected_blocks.append(corrected_block)
        
        # Update statistics
        self.application_stats = {
            'total_blocks': len(corrected_blocks),
            'fixes_applied': fixes_applied,
            'blocks_unchanged': blocks_unchanged,
            'categories_fixed': categories_fixed
        }
        
        self.logger.info(f"Fix application complete: {fixes_applied} fixes applied, {blocks_unchanged} unchanged")
        
        return corrected_blocks
    
    def create_minimal_output(self, corrected_blocks: List[CorrectedBlock]) -> Dict[str, Any]:
        """
        Create minimal output format with only block_id and translated_block.
        
        Args:
            corrected_blocks: List of CorrectedBlock objects
            
        Returns:
            Dictionary with minimal corrected translation data
        """
        minimal = CorrectedTranslationMinimal.from_corrected_blocks(corrected_blocks)
        return minimal.model_dump()
    
    def get_application_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the fix application process.
        
        Returns:
            Dictionary with application statistics
        """
        return self.application_stats.copy()
    
    def generate_diff_summary(
        self,
        corrected_blocks: List[CorrectedBlock]
    ) -> Dict[str, Any]:
        """
        Generate a summary of changes made.
        
        Args:
            corrected_blocks: List of CorrectedBlock objects
            
        Returns:
            Dictionary with diff summary
        """
        fixed_blocks = [b for b in corrected_blocks if b.fix_applied]
        
        summary = {
            'total_changes': len(fixed_blocks),
            'changes_by_category': {},
            'sample_changes': []
        }
        
        # Count by category
        for block in fixed_blocks:
            category = block.fix_category.value if block.fix_category else "unknown"
            if category not in summary['changes_by_category']:
                summary['changes_by_category'][category] = 0
            summary['changes_by_category'][category] += 1
        
        # Add sample changes (first 5)
        for block in fixed_blocks[:5]:
            summary['sample_changes'].append({
                'block_id': block.block_id,
                'original': block.original_translation,
                'fixed': block.translated_block,
                'reason': block.fix_reason,
                'category': block.fix_category.value if block.fix_category else "unknown"
            })
        
        return summary