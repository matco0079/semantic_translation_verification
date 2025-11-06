# Translation Verification Module

A standalone module for analyzing and improving translation quality using LLM-based analysis with selective fixing philosophy.

NOTE: older runs had a different output and input structure. check last run to see updated structure.

## Features

- **LLM-based translation quality analysis** - Uses advanced language models to identify translation issues
- **Selective fix application** - Only proposes fixes for genuinely problematic translations
- **Minimal, focused output** - Streamlined output with only essential files
- **Support for multiple LLM providers** - OpenAI (GPT-4, GPT-5) and Anthropic (Claude)
- **Integrated input format** - Single JSON file containing both original and translated text

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd translation_verification
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up API keys:
```bash
# Create .env file
cp .env.example .env

# Edit .env and add your API keys:
# OPENAI_API_KEY=sk-your-openai-api-key
# ANTHROPIC_API_KEY=sk-ant-your-anthropic-api-key
```

## Input Format

The module expects a single integrated JSON file containing original and translated text blocks:

```json
[
  {
    "block_id": 0,
    "original_block": "Original text in source language",
    "translated_block": "Translated text in target language"
  },
  {
    "block_id": 1,
    "original_block": "Another original text block",
    "translated_block": "Another translated text block"
  }
]
```

### Fields:
- `block_id` (integer): Unique identifier for each text block
- `original_block` (string): Original text in the source language
- `translated_block` (string): Translated text in the target language

## Output Format

The module generates a timestamped output directory with three files:

```
data/output/run_YYYYMMDD_HHMMSS/
├── analysis_report.json         # Complete analysis results with statistics
├── corrected_translation_minimal.json  # Corrected translations in integrated format
└── PROMPT.txt                   # LLM prompt used for analysis
```

### analysis_report.json
Contains:
- List of identified issues and fixes
- Analysis statistics (total blocks, fix rate, categories)
- Model configuration used

### corrected_translation_minimal.json
Same format as input, with corrected translations applied:
```json
[
  {
    "block_id": 0,
    "original_block": "Original text",
    "translated_block": "Corrected translation (if fix was needed)"
  }
]
```

### PROMPT.txt
The exact prompt sent to the LLM for transparency and debugging.

## Usage

### Basic Usage

```bash
python analyze_translation.py --input data/input/sample.json
```

### Advanced Options

```bash
python analyze_translation.py \
  --input data/input/sample.json \
  --model gpt-5 \
  --temperature 0.7 \
  --reasoning high \
  --output-dir data/output
```

### Command Line Arguments

- `--input` (required): Path to integrated JSON file with original and translated blocks
- `--model`: LLM model to use (default: `gpt-4.1-2025-04-14`)
  - OpenAI: `gpt-4.1-2025-04-14`, `gpt-5`, `gpt-5-mini`, `gpt-5-nano`
  - Anthropic: `claude-3-opus-20240229`, `claude-3-sonnet-20240229`
- `--temperature`: Temperature for model (default: `0.7`, range: 0.0-1.0)
- `--reasoning`: Reasoning level for analysis (choices: `none`, `minimal`, `low`, `medium`, `high`, default: `medium`)
- `--output-dir`: Directory for output files (default: `data/output`)

### Using the Convenience Script

```bash
# Make the script executable (first time only)
chmod +x run_analysis.sh

# Run with default settings
./run_analysis.sh

# Run with custom input
./run_analysis.sh path/to/your/input.json

# Recommended usage with GPT-5 and high reasoning
./run_analysis.sh data/input/gpt-4.1_semantic_translation.json --model gpt-5 --reasoning high
```

## Example

1. Prepare your input file:
```json
[
  {
    "block_id": 0,
    "original_block": "Hello, how are you today?",
    "translated_block": "Bonjour, comment allez-vous aujourd'hui?"
  },
  {
    "block_id": 1,
    "original_block": "The weather is nice.",
    "translated_block": "Le temps est beau."
  }
]
```

2. Run the analysis:
```bash
python analyze_translation.py --input example.json --model gpt-5 --reasoning medium
```

3. Check the output:
```
data/output/run_20251106_143022/
├── analysis_report.json         # Detailed analysis results
├── corrected_translation_minimal.json  # Final corrected translations
└── PROMPT.txt                   # LLM prompt used
```

## Quality Scoring

The module provides a quality score based on the fix rate:
- ⭐⭐⭐⭐⭐ **Excellent** (90-100/100): Few to no issues found
- ⭐⭐⭐⭐ **Very Good** (80-89/100): Minor issues identified
- ⭐⭐⭐ **Good** (70-79/100): Some issues requiring attention
- ⭐⭐ **Needs Improvement** (<70/100): Significant issues found

## Selective Fixing Philosophy

The module emphasizes **selective fixing** - it analyzes all translation blocks but only proposes fixes for genuine issues:

- **Semantic errors** - Incorrect meaning or significant omissions
- **Grammar errors** - Conjugation, agreement, or syntax issues
- **Register mismatches** - Inappropriate formality level
- **Cultural adaptation issues** - Mishandled idioms or references
- **Dubbing compatibility** - Severe length mismatches affecting lip-sync

The analyzer avoids unnecessary changes to translations that are functional even if not perfect.

## API Requirements

You need at least one of the following API keys:
- **OpenAI API Key**: For GPT models
- **Anthropic API Key**: For Claude models

Add your API key(s) to the `.env` file in the module root directory.

## Troubleshooting

### API Key Issues
- Ensure your `.env` file is in the module root directory
- Check that API keys are correctly formatted
- Verify API key has sufficient credits/permissions

### Input Format Errors
- Validate JSON syntax using a JSON validator
- Ensure all required fields (`block_id`, `original_block`, `translated_block`) are present
- Check that `block_id` values are unique

### Output Issues
- Ensure write permissions for the output directory
- Check available disk space
- Review error messages in console output

## Contributing

When contributing to this module:
1. Maintain the integrated input/output format
2. Keep the selective fixing philosophy
3. Ensure all changes are backward compatible
4. Add appropriate error handling
5. Update documentation as needed

## License

[Add your license information here]

## Contact

[Add contact information or link to issues page]