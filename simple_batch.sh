#!/bin/bash

# Simple Batch FST Processing Script
# Quick and easy version for basic batch processing
# Usage: ./simple_batch.sh <fst_file> <input_directory>

set -e

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FOMA_FILTER_DIR="${SCRIPT_DIR}/foma-filter"
FOMA_LIB_DIR="${SCRIPT_DIR}/foma"

# Check arguments
if [[ $# -lt 2 ]]; then
    echo "Usage: $0 <fst_file> <input_directory> [output_suffix]"
    echo "Example: $0 model.foma /path/to/wordlists/ .filtered"
    exit 1
fi

FST_FILE="$1"
INPUT_DIR="$2"
OUTPUT_SUFFIX="${3:-.filtered}"

# Validate inputs
if [[ ! -f "$FST_FILE" ]]; then
    echo "Error: FST file not found: $FST_FILE"
    exit 1
fi

if [[ ! -d "$INPUT_DIR" ]]; then
    echo "Error: Input directory not found: $INPUT_DIR"
    exit 1
fi

if [[ ! -f "$FOMA_FILTER_DIR/foma_filter" ]]; then
    echo "Error: foma_filter not found. Please build it first."
    exit 1
fi

# Set library path
export DYLD_LIBRARY_PATH="$FOMA_LIB_DIR"
export LD_LIBRARY_PATH="$FOMA_LIB_DIR"

echo "Processing files in $INPUT_DIR with FST $FST_FILE"
echo "Output suffix: $OUTPUT_SUFFIX"
echo "Starting..."

# Process files
count=0
success=0

for file in "$INPUT_DIR"/*; do
    if [[ -f "$file" ]]; then
        output_file="${file}${OUTPUT_SUFFIX}"
        
        # Skip if output already exists
        if [[ -f "$output_file" ]]; then
            echo "Skipping $file (output exists)"
            continue
        fi
        
        ((count++))
        echo "Processing $count: $(basename "$file")"
        
        if "$FOMA_FILTER_DIR/foma_filter" "$FST_FILE" "$file" --quiet --success > "$output_file" 2>/dev/null; then
            ((success++))
            echo "  -> Success: $(wc -l < "$output_file") results"
        else
            echo "  -> Failed"
            rm -f "$output_file"
        fi
    fi
done

echo ""
echo "Completed: $success/$count files processed successfully"