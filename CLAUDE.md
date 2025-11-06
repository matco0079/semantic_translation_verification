# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

### Running Analysis
```bash
# Basic analysis with default settings
python analyze_translation.py --input data/input/sample.json

# Recommended usage with GPT-5 and high reasoning
python analyze_translation.py --input data/input/gpt-4.1_semantic_translation.json --model gpt-5 --reasoning high

# Using convenience script
./run_analysis.sh data/input/sample.json --model gpt-5 --reasoning high
```

### Available Models
- OpenAI: `gpt-4.1-2025-04-14`, `gpt-5`, `gpt-5-mini`, `gpt-5-nano`, `gpt-5-pro`
- Additional: `o3`, `o4` (reasoning models)

### Development Requirements
```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env to add OPENAI_API_KEY
```

## Architecture

### Core Modules
The system follows a three-stage pipeline architecture:

1. **TranslationQualityAnalyzer** (`core/quality_analyzer.py`): Analyzes translation quality using LLMs with selective fixing philosophy - only proposes fixes for genuine issues (semantic errors, grammar problems, register mismatches, cultural adaptation issues)

2. **FixApplicator** (`core/fix_applicator.py`): Applies approved fixes to create corrected translations while preserving block structure

3. **ReportGenerator** (`core/report_generator.py`): Generates analysis reports with statistics and quality scoring

### Data Flow
1. **Input**: Integrated JSON with `block_id`, `original_block`, `translated_block`
2. **Analysis**: LLM evaluates translation quality block by block
3. **Output**: Minimal three-file structure in timestamped directory:
   - `analysis_report.json` - Complete analysis with statistics
   - `corrected_translation_minimal.json` - Final corrected translations
   - `PROMPT.txt` - LLM prompt used for transparency

### Key Design Principles
- **Selective Fixing**: Respects original translator's work - only fixes clear errors
- **Minimal Output**: Streamlined output with only essential files
- **Transparency**: Saves exact prompts used for debugging and reproducibility
- **Quality Scoring**: Provides fix rate percentage and star rating (⭐⭐ to ⭐⭐⭐⭐⭐)

### LLM Integration
- Uses `utils/llm_interface.py` for OpenAI API integration
- OpenAI-only implementation (Anthropic support removed)
- Configurable temperature and reasoning levels
- Text-based response parsing with robust multiformat support
- Handles both single-line and multiline LLM responses
- Supports quoted and unquoted block IDs in responses

### Important Notes
- **GPT-5 models**: Do not support custom temperature values (always use default temperature=1.0)
- **Reasoning models** (o3, o4, gpt-5): Support reasoning_effort parameter for enhanced analysis
- **Response parsing**: Enhanced parser handles various LLM output formats automatically