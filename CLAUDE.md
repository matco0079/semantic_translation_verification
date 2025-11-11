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

### Multi-Pass Analysis
```bash
# Single pass (default)
python analyze_translation.py --input data/input/sample.json

# Multi-pass for iterative refinement (recommended for higher quality)
python analyze_translation.py --input data/input/sample.json --passes 3 --model gpt-5 --reasoning high

# Using convenience script with multiple passes
./run_analysis.sh data/input/sample.json --passes 2 --model gpt-5 --reasoning high
```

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
2. **Analysis**: LLM evaluates translation quality block by block using OpenAI structured output
3. **Multi-Pass Processing**: Optional iterative refinement using corrected output as input for subsequent passes
4. **Output**: Pass-specific directories with multi-pass summary:

**Single Pass:**
```
run_20251111_122439/
├── analysis_report.json
├── corrected_translation_minimal.json
└── PROMPT.txt
```

**Multi-Pass:**
```
run_20251111_122439/
├── pass_1/
│   ├── pass_input.json                  # Input for this pass (original)
│   ├── analysis_report.json             # Analysis results
│   ├── corrected_translation_minimal.json # Corrections applied
│   ├── PROMPT.txt                       # LLM prompt used
│   └── summary.txt                      # Human-readable summary
├── pass_2/
│   ├── pass_input.json                  # Input for this pass (Pass 1 output)
│   └── (same structure)
├── pass_3/
│   ├── pass_input.json                  # Input for this pass (Pass 2 output)
│   └── (same structure)
├── multi_pass_summary.json              # Overall statistics
└── final_corrected_translation.json     # Final result
```

### Key Design Principles
- **Selective Fixing**: Respects original translator's work - only fixes clear errors
- **Structured Output**: Uses OpenAI's beta.chat.completions.parse() with Pydantic models for type-safe responses
- **Multi-Pass Capability**: Iterative refinement with early termination when no issues found
- **Minimal Output**: Streamlined output with only essential files
- **Transparency**: Saves exact prompts used for debugging and reproducibility
- **Quality Scoring**: Provides fix rate percentage and star rating (⭐⭐ to ⭐⭐⭐⭐⭐)
- **Diminishing Returns Tracking**: Shows fixes per pass to measure iterative improvement

### LLM Integration
- Uses `utils/llm_interface.py` for OpenAI API integration with structured output
- OpenAI-only implementation (Anthropic support removed)
- **Pydantic Models**: All LLM responses are parsed into type-safe Pydantic models
- **Structured Output**: Uses OpenAI's `beta.chat.completions.parse()` for reliable parsing
- **No Text Parsing**: Eliminated regex-based parsing - direct model-to-object mapping
- Configurable temperature and reasoning levels
- Generic LLM interface supports any Pydantic response model

### Important Notes
- **GPT-5 models**: Do not support custom temperature values (always use default temperature=1.0)
- **Reasoning models** (o3, o4, gpt-5): Support reasoning_effort parameter for enhanced analysis
- **Structured Output**: OpenAI returns Pydantic models directly - no parsing errors
- **Multi-Pass Early Termination**: Automatically stops when a pass finds no issues
- **Pass Limit**: Maximum 10 passes to prevent excessive API usage

## Code Quality Standards
- **Clean, focused code**: Write clear, purposeful code without complexity or bloat
- **No backwards compatibility**: Focus on current best practices, avoid legacy support code
- **No redundant code**: Eliminate duplication and unnecessary abstractions
- **Clear logging**: Implement straightforward logging without misleading fallbacks
- **Clear failures**: Fail fast with explicit error messages and no silent failures

## Technology Standards
- **OpenAI Structured Output**: Use Pydantic models for type-safe configuration and OpenAI structured output
- **Use OpenAI SDK**: Default to the official OpenAI SDK and `beta.chat.completions.parse()` for structured responses
- **Type safety**: Leverage Pydantic for data validation, serialization, and configuration management
- **Modular Prompts**: Separate prompts module under `prompts/` folder for maintainability
- **Centralized LLM Interface**: Handles all API calls with cost tracking and generic response model support
- **No Text Parsing**: Use structured output exclusively - eliminate regex/string parsing
- **Multi-Pass Architecture**: Clean separation between single-pass pipeline and multi-pass orchestration