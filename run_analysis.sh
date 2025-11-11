#!/bin/bash

# Translation Verification Module - Quick Run Script

echo "=========================================="
echo "Translation Verification Module"
echo "=========================================="

# Default values
INPUT=""
MODEL="gpt-4.1-2025-04-14"
TEMP="0.7"
REASONING="medium"
OUTPUT_DIR="data/output"
PASSES="1"

# Parse command line arguments
if [ $# -eq 0 ]; then
    # No arguments - show help
    echo "Usage: ./run_analysis.sh [INPUT_FILE] [options]"
    echo ""
    echo "Arguments:"
    echo "  INPUT_FILE           Path to integrated JSON input file"
    echo ""
    echo "Options:"
    echo "  --model MODEL        Model to use (default: gpt-4.1-2025-04-14)"
    echo "                       Options: gpt-4.1-2025-04-14, gpt-5, gpt-5-mini, gpt-5-nano"
    echo "  --temp TEMP          Temperature (default: 0.7)"
    echo "  --reasoning LEVEL    Reasoning level: none, minimal, low, medium, high (default: medium)"
    echo "  --passes NUM         Number of verification passes (default: 1, max: 10)"
    echo "  --output-dir DIR     Output directory (default: data/output)"
    echo "  --help               Show this help message"
    echo ""
    echo "Examples:"
    echo "  ./run_analysis.sh data/input/sample.json"
    echo "  ./run_analysis.sh data/input/sample.json --model gpt-5 --reasoning high"
    echo "  ./run_analysis.sh data/input/sample.json --passes 3 --model gpt-5"
    echo "  ./run_analysis.sh data/input/sample.json --temp 0.5 --reasoning low"
    exit 1
fi

# First argument is the input file if it doesn't start with --
if [[ ! "$1" == --* ]]; then
    INPUT="$1"
    shift
fi

# Parse remaining arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --model)
            MODEL="$2"
            shift 2
            ;;
        --temp)
            TEMP="$2"
            shift 2
            ;;
        --reasoning)
            REASONING="$2"
            shift 2
            ;;
        --passes)
            PASSES="$2"
            shift 2
            ;;
        --output-dir)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --help)
            echo "Usage: ./run_analysis.sh INPUT_FILE [options]"
            echo ""
            echo "Arguments:"
            echo "  INPUT_FILE           Path to integrated JSON input file"
            echo ""
            echo "Options:"
            echo "  --model MODEL        Model to use (default: gpt-4.1-2025-04-14)"
            echo "                       Options: gpt-4.1-2025-04-14, gpt-5, gpt-5-mini, gpt-5-nano"
            echo "  --temp TEMP          Temperature (default: 0.7)"
            echo "  --reasoning LEVEL    Reasoning level: none, minimal, low, medium, high (default: medium)"
            echo "  --passes NUM         Number of verification passes (default: 1, max: 10)"
            echo "  --output-dir DIR     Output directory (default: data/output)"
            echo ""
            echo "Examples:"
            echo "  ./run_analysis.sh data/input/sample.json"
            echo "  ./run_analysis.sh data/input/sample.json --model gpt-5 --reasoning high"
            echo "  ./run_analysis.sh data/input/sample.json --passes 3 --model gpt-5"
            exit 0
            ;;
        *)
            if [ -z "$INPUT" ]; then
                INPUT="$1"
                shift
            else
                echo "Unknown option: $1"
                echo "Use --help for usage information"
                exit 1
            fi
            ;;
    esac
done

# Check if input file is specified
if [ -z "$INPUT" ]; then
    echo "Error: No input file specified"
    echo "Use --help for usage information"
    exit 1
fi

# Check if input file exists
if [ ! -f "$INPUT" ]; then
    echo "Error: Input file not found: $INPUT"
    exit 1
fi

# Run the analysis
echo "Configuration:"
echo "  Input: $INPUT"
echo "  Model: $MODEL"
echo "  Temperature: $TEMP"
echo "  Reasoning: $REASONING"
echo "  Passes: $PASSES"
echo "  Output Dir: $OUTPUT_DIR"
echo ""
echo "Starting analysis..."
echo "=========================================="

python analyze_translation.py \
    --input "$INPUT" \
    --model "$MODEL" \
    --temperature "$TEMP" \
    --reasoning "$REASONING" \
    --passes "$PASSES" \
    --output-dir "$OUTPUT_DIR"

echo ""
echo "=========================================="
echo "Analysis complete! Check $OUTPUT_DIR for results."