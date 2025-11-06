"""
Translation Verification Module

A standalone AI-powered translation quality analysis system.
"""

__version__ = "1.0.0"
__author__ = "Mimesis"

from .core import (
    TranslationQualityAnalyzer,
    FixApplicator,
    ReportGenerator
)

__all__ = [
    "TranslationQualityAnalyzer",
    "FixApplicator", 
    "ReportGenerator"
]