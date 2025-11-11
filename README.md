# Translation Verification Module - Technical Documentation

**Internal technical documentation for the AI-powered translation quality analysis pipeline.**

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Pipeline Flow](#pipeline-flow)
3. [Core Components](#core-components)
4. [Data Models](#data-models)
5. [Usage Examples](#usage-examples)
6. [Development Guide](#development-guide)
7. [Performance & Debugging](#performance--debugging)

## Architecture Overview

### System Design
```
Input (JSON) → Quality Analyzer → Fix Applicator → Report Generator → Output
                      ↓                ↓                 ↓
                 Pydantic Models   Pydantic Models  Pydantic Models
                      ↓                ↓                 ↓
                  OpenAI API      Selective Logic   Statistics
```

### Key Design Principles
- **Structured Output**: Uses OpenAI's `beta.chat.completions.parse()` with Pydantic models - no text parsing
- **Type Safety**: All data validated through Pydantic models before processing
- **Selective Fixing**: Only fixes genuine issues, respects translator's stylistic choices
- **Multi-Pass Architecture**: Iterative refinement with early termination on quality achievement

## Pipeline Flow

### Single Pass Execution
```python
# analyze_translation.py:main() orchestrates the pipeline

1. Load input data (integrated JSON with original + translated blocks)
2. TranslationQualityAnalyzer.analyze_translation_quality()
   - Constructs prompt with system + analysis instructions
   - Calls OpenAI with structured output (TranslationAnalysisResponse model)
   - Returns List[TranslationFix] and AnalysisStatistics
3. FixApplicator.apply_fixes()
   - Applies fixes selectively based on block_id matching
   - Returns List[CorrectedBlock] with fix metadata
4. ReportGenerator.generate_analysis_report()
   - Aggregates statistics and creates AnalysisReport model
   - Saves JSON report and human-readable summary
```

### Multi-Pass Execution
```python
# Pass-to-pass data flow
for pass_num in range(1, args.passes + 1):
    if pass_num == 1:
        current_input = original_data
    else:
        # prepare_next_pass_input() merges corrections
        current_input = prepare_next_pass_input(current_input, previous_corrections)
    
    fixes = analyzer.analyze()
    if len(fixes) == 0:  # Early termination
        break
    corrected_blocks = applicator.apply_fixes()
    report = generator.generate_report()
```

## Core Components

### 1. TranslationQualityAnalyzer (`core/quality_analyzer.py`)

**Main Method:**
```python
def analyze_translation_quality(
    integrated_data: List[Dict[str, Any]],
    model_name: str = "gpt-4.1-2025-04-14",
    temperature: float = 0.7,
    reasoning_level: str = "medium"
) -> Tuple[List[TranslationFix], AnalysisStatistics]
```

**Key Features:**
- Constructs analysis prompt using `prompts.get_analysis_prompt()`
- Uses `LLMInterface.call_with_structured_output()` for type-safe responses
- Returns Pydantic models directly from OpenAI
- Tracks statistics: fix categories, rates, quality scores

**Implementation Details:**
```python
# Lines 48-120 in quality_analyzer.py
response = self.llm.call_with_structured_output(
    prompt=full_prompt,
    response_model=TranslationAnalysisResponse,  # Pydantic model
    model_name=model_name,
    temperature=temperature,
    reasoning_level=reasoning_level
)
# OpenAI returns TranslationAnalysisResponse directly
fixes = response.fixes  # List[TranslationFix]
```

### 2. FixApplicator (`core/fix_applicator.py`)

**Main Method:**
```python
def apply_fixes(
    integrated_data: List[Dict[str, Any]],
    fixes: List[TranslationFix],
    preserve_original: bool = False
) -> List[CorrectedBlock]
```

**Key Features:**
- Creates block_id → fix mapping for O(1) lookups
- Preserves original translations in metadata
- Returns CorrectedBlock models with fix tracking

**Selective Fix Logic:**
```python
# Lines 51-80 in fix_applicator.py
for item in integrated_data:
    block_id = item['block_id']
    if block_id in fixes_map:
        # Apply fix
        fix = fixes_map[block_id]
        corrected_block = CorrectedBlock(
            block_id=block_id,
            original_block=item['original_block'],
            translated_block=fix.fix,  # New translation
            original_translation=item['translated_block'],  # Preserved
            fix_applied=True,
            fix_reason=fix.reason,
            fix_category=fix.category
        )
    else:
        # Keep original - no fix needed
        corrected_block = CorrectedBlock(
            block_id=block_id,
            original_block=item['original_block'],
            translated_block=item['translated_block'],
            fix_applied=False
        )
```

### 3. ReportGenerator (`core/report_generator.py`)

**Main Method:**
```python
def generate_analysis_report(
    fixes: List[TranslationFix],
    statistics: AnalysisStatistics,
    model_name: str,
    temperature: float,
    reasoning_level: str,
    input_file: str,
    output_directory: str
) -> AnalysisReport
```

**Report Structure:**
```python
AnalysisReport(
    timestamp=datetime,
    input_file=str,
    model_configuration=ModelConfig,
    statistics=AnalysisStatistics,
    fixes=List[TranslationFix],
    quality_summary=QualitySummary
)
```

### 4. LLMInterface (`utils/llm_interface.py`)

**Generic Structured Output Handler:**
```python
def call_with_structured_output(
    prompt: str,
    response_model: Type[T],  # Any Pydantic model
    model_name: str = "gpt-4.1-2025-04-14",
    temperature: float = 0.7,
    reasoning_level: Optional[str] = None
) -> T
```

**Key Implementation:**
```python
# Lines 70-100 in llm_interface.py
completion = self.client.beta.chat.completions.parse(
    model=model_name,
    messages=[
        {"role": "system", "content": system_message},
        {"role": "user", "content": prompt}
    ],
    temperature=actual_temperature,
    response_format=response_model,  # Pydantic model class
    **extra_params  # reasoning_effort for o3/o4/gpt-5
)
return completion.choices[0].message.parsed  # Returns instance of response_model
```

## Data Models

### Input/Output Models (`models.py`)

```python
# Core translation unit
class TranslationBlock(BaseModel):
    block_id: int
    original_block: str
    translated_block: str

# Fix proposal from analyzer
class TranslationFix(BaseModel):
    block_id: int
    original_block: str
    translated_block: str  # Current translation
    fix: str  # Proposed correction
    reason: str
    category: FixCategory  # Enum: SEMANTIC_ERROR, GRAMMAR_ERROR, etc.

# OpenAI structured response
class TranslationAnalysisResponse(BaseModel):
    fixes: List[TranslationFix]  # Empty if no issues

# Block after fix application
class CorrectedBlock(BaseModel):
    block_id: int
    original_block: str
    translated_block: str  # Final translation
    original_translation: Optional[str]  # Before fix
    fix_applied: bool
    fix_reason: Optional[str]
    fix_category: Optional[FixCategory]
```

## Usage Examples

### CLI Usage
```bash
# Basic single pass
python analyze_translation.py --input data/input/sample.json

# Multi-pass with GPT-5 and high reasoning
python analyze_translation.py \
    --input data/input/sample.json \
    --model gpt-5 \
    --reasoning high \
    --passes 3

# Using convenience script
./run_analysis.sh data/input/sample.json --model gpt-5 --passes 2
```

### Programmatic Usage
```python
from core import TranslationQualityAnalyzer, FixApplicator, ReportGenerator
from models import TranslationBlock
import json

# Load your data
with open('input.json', 'r') as f:
    data = json.load(f)

# Initialize components
analyzer = TranslationQualityAnalyzer()
applicator = FixApplicator()
generator = ReportGenerator()

# Run analysis
fixes, stats = analyzer.analyze_translation_quality(
    integrated_data=data,
    model_name="gpt-5",
    reasoning_level="high"
)

# Apply fixes
corrected_blocks = applicator.apply_fixes(data, fixes)

# Generate report
report = generator.generate_analysis_report(
    fixes=fixes,
    statistics=stats,
    model_name="gpt-5",
    temperature=0.7,
    reasoning_level="high",
    input_file="input.json",
    output_directory="output/"
)
```

### Extending the Pipeline
```python
# Add custom fix category
from models import FixCategory
from enum import Enum

class CustomFixCategory(str, Enum):
    SEMANTIC_ERROR = "semantic_error"
    GRAMMAR_ERROR = "grammar_error"
    CUSTOM_ISSUE = "custom_issue"  # New category

# Custom prompt modification
from prompts import get_analysis_prompt

def custom_analysis_prompt(blocks):
    base_prompt = get_analysis_prompt(blocks)
    return base_prompt + "\n\nAdditional instructions: ..."

# Custom post-processing
def post_process_fixes(fixes: List[TranslationFix]):
    # Filter or modify fixes
    return [f for f in fixes if f.category != FixCategory.OTHER]
```

## Development Guide

### Adding New Models
```python
# In llm_interface.py, update MODEL_CONFIGS
MODEL_CONFIGS = {
    "new-model": {
        "supports_temperature": False,
        "supports_reasoning": True,
        "default_temperature": 1.0
    }
}
```

### Modifying Prompts
```python
# prompts/translation_analysis.py
SYSTEM_PROMPT = """..."""  # Core instructions

def get_analysis_prompt(blocks: List[TranslationBlock]) -> str:
    # Dynamic prompt construction
    return f"""
    {ANALYSIS_INSTRUCTIONS}
    
    Blocks to analyze:
    {format_blocks(blocks)}
    """
```

### Custom Validation
```python
# In models.py, add validators
class TranslationFix(BaseModel):
    fix: str
    
    @field_validator('fix')
    def fix_must_be_different(cls, v, info):
        if v == info.data.get('translated_block'):
            raise ValueError("Fix must differ from original")
        return v
```

## Performance & Debugging

### Cost Optimization
```python
# Temperature settings (lower = cheaper for some models)
--temperature 0.3  # More deterministic, potentially lower cost

# Model selection
--model gpt-5-mini  # Faster, cheaper than gpt-5

# Early termination in multi-pass
--passes 5  # Will stop early if no fixes found
```

### Debugging Tips

**1. Analyze prompt generation:**
```bash
# Prompts saved automatically
cat data/output/run_*/pass_1/PROMPT.txt
```

**2. Track pass-to-pass changes:**
```bash
# Compare inputs between passes
diff data/output/run_*/pass_1/pass_input.json \
     data/output/run_*/pass_2/pass_input.json
```

**3. Enable debug logging:**
```bash
export LOG_LEVEL=DEBUG
python analyze_translation.py --input sample.json
# Check logs/translation_verification.log
```

**4. Monitor API calls:**
```python
# In llm_interface.py:85
logger.debug(f"API Request: {model_name}, temp={temperature}")
logger.debug(f"Response parsed: {type(response).__name__}")
```

### Common Issues

**Issue: No fixes in multi-pass**
```python
# Check diminishing returns in multi_pass_summary.json
{
  "diminishing_returns": [15, 3, 0],  # Fixes per pass
  "early_termination": true,
  "termination_reason": "No fixes found in pass"
}
```

**Issue: High API costs**
```python
# Solution: Use reasoning levels strategically
--reasoning minimal  # For initial passes
--reasoning high     # Only for final validation
```

**Issue: Structured output parsing**
```python
# OpenAI handles this internally, but if errors:
try:
    response = completion.choices[0].message.parsed
except Exception as e:
    logger.error(f"Parsing failed: {e}")
    # Fallback to text parsing (not recommended)
```

## Model Support Matrix

| Model | Temperature | Reasoning | Notes |
|-------|------------|-----------|-------|
| gpt-4.1-2025-04-14 | ✓ | ✗ | Stable, reliable |
| gpt-5 | ✗ (1.0) | ✓ | Best quality |
| gpt-5-mini | ✗ (1.0) | ✓ | Fast, cost-effective |
| gpt-5-nano | ✗ (1.0) | ✓ | Minimal cost |
| o3 | ✗ (1.0) | ✓ | Deep reasoning |
| o4 | ✗ (1.0) | ✓ | Advanced reasoning |

## File Structure Reference
```
translation_verification/
├── core/
│   ├── quality_analyzer.py:48-120    # OpenAI structured output integration
│   ├── fix_applicator.py:51-80       # Selective fix logic
│   └── report_generator.py:45-90     # Report generation
├── prompts/
│   └── translation_analysis.py:15-50 # Prompt templates
├── utils/
│   ├── llm_interface.py:70-100      # Generic Pydantic parsing
│   └── logger.py:138-175            # Logging utilities
├── models.py:26-80                  # All Pydantic models
└── analyze_translation.py:176-360   # Multi-pass orchestration
```

## Quick Reference

### Environment Variables
```bash
OPENAI_API_KEY=sk-...  # Required
LOG_LEVEL=INFO         # INFO, DEBUG, ERROR
```

### Key Functions
- `analyze_translation.main()` - Entry point
- `prepare_next_pass_input()` - Pass chaining
- `TranslationQualityAnalyzer.analyze_translation_quality()` - Core analysis
- `FixApplicator.apply_fixes()` - Fix application
- `LLMInterface.call_with_structured_output()` - OpenAI wrapper

### Output Files
- `pass_N/pass_input.json` - Input for each pass
- `pass_N/analysis_report.json` - Detailed analysis
- `pass_N/corrected_translation_minimal.json` - Fixed translations
- `multi_pass_summary.json` - Overall statistics
- `final_corrected_translation.json` - Final output