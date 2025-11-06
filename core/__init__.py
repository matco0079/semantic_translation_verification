"""
Translation Quality Analyzer Package

Modular components for analyzing and improving translation quality.
"""

from .quality_analyzer import TranslationQualityAnalyzer
from .fix_applicator import FixApplicator
from .report_generator import ReportGenerator

__all__ = [
    'TranslationQualityAnalyzer',
    'FixApplicator', 
    'ReportGenerator'
]

__version__ = '1.0.0'