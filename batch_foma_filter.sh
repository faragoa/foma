#!/bin/bash

# Batch FST Processing Script
# Processes thousands of large wordlist files using foma_filter
# Usage: ./batch_foma_filter.sh <fst_file> <input_directory> [options]

set -e  # Exit on any error

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FOMA_FILTER_DIR="${SCRIPT_DIR}/foma-filter"  # Adjust path as needed
FOMA_LIB_DIR="${SCRIPT_DIR}/foma"          # Adjust path as needed

# Default values
PARALLEL_JOBS=$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo "4")
OUTPUT_SUFFIX=".filtered"
FILTER_OPTIONS=""
VERBOSE=false
DRY_RUN=false
RESUME=false

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Help function
show_help() {
    echo "Usage: $0 <fst_file> <input_directory> [options]"
    echo ""
    echo "Process thousands of wordlist files through FST using foma_filter"
    echo ""
    echo "Arguments:"
    echo "  fst_file        Path to the FST binary file (.foma)"
    echo "  input_directory Directory containing input wordlist files"
    echo ""
    echo "Options:"
    echo "  -j, --jobs N           Number of parallel jobs (default: auto-detect)"
    echo "  -o, --output-suffix S  Output file suffix (default: '.filtered')"
    echo "  -q, --quiet           Pass --quiet to foma_filter (suppress headers)"
    echo "  -s, --success         Pass --success to foma_filter (only successful results)"
    echo "  -p, --pattern GLOB    File pattern to process (default: '*')"
    echo "  -v, --verbose         Verbose output"
    echo "  -n, --dry-run         Show what would be processed without doing it"
    echo "  -r, --resume          Skip files that already have output files"
    echo "  -h, --help            Show this help message"
    echo ""
    echo "Examples:"
    echo "  # Basic usage"
    echo "  $0 model.foma /path/to/wordlists/"
    echo ""
    echo "  # Process with 8 parallel jobs, quiet mode, success-only"
    echo "  $0 model.foma /path/to/wordlists/ -j 8 -q -s"
    echo ""
    echo "  # Process only .txt files, resume interrupted batch"
    echo "  $0 model.foma /path/to/wordlists/ -p '*.txt' -r"
    echo ""
    echo "  # Dry run to see what would be processed"
    echo "  $0 model.foma /path/to/wordlists/ -n"
}

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_verbose() {
    if [[ "$VERBOSE" == "true" ]]; then
        echo -e "${NC}[VERBOSE] $1"
    fi
}

# Check if required tools exist
check_dependencies() {
    if [[ ! -f "$FOMA_FILTER_DIR/foma_filter" ]]; then
        log_error "foma_filter not found at $FOMA_FILTER_DIR/foma_filter"
        log_error "Please build foma_filter first or adjust FOMA_FILTER_DIR"
        exit 1
    fi
    
    if [[ ! -f "$FOMA_LIB_DIR/libfoma.dylib" ]] && [[ ! -f "$FOMA_LIB_DIR/libfoma.so" ]]; then
        log_error "libfoma not found at $FOMA_LIB_DIR"
        log_error "Please build libfoma first or adjust FOMA_LIB_DIR"
        exit 1
    fi
    
    if ! command -v parallel >/dev/null 2>&1; then
        log_warning "GNU parallel not found. Using basic parallel processing."
        USE_GNU_PARALLEL=false
    else
        USE_GNU_PARALLEL=true
    fi
}

# Process a single file
process_file() {
    local fst_file="$1"
    local input_file="$2"
    local output_file="$3"
    local filter_options="$4"
    
    log_verbose "Processing: $input_file -> $output_file"
    
    # Check if we should skip (resume mode)
    if [[ "$RESUME" == "true" ]] && [[ -f "$output_file" ]]; then
        log_verbose "Skipping $input_file (output already exists)"
        return 0
    fi
    
    # Create temporary output file
    local temp_output="${output_file}.tmp.$$"
    
    # Set library path and run foma_filter
    export DYLD_LIBRARY_PATH="$FOMA_LIB_DIR"
    export LD_LIBRARY_PATH="$FOMA_LIB_DIR"
    
    if "$FOMA_FILTER_DIR/foma_filter" "$fst_file" "$input_file" $filter_options > "$temp_output" 2>/dev/null; then
        mv "$temp_output" "$output_file"
        log_verbose "Completed: $input_file"
        return 0
    else
        rm -f "$temp_output"
        log_error "Failed to process: $input_file"
        return 1
    fi
}

# Export function for parallel processing
export -f process_file log_verbose log_error

# Main processing function
main() {
    local fst_file="$1"
    local input_dir="$2"
    
    # Validate inputs
    if [[ ! -f "$fst_file" ]]; then
        log_error "FST file not found: $fst_file"
        exit 1
    fi
    
    if [[ ! -d "$input_dir" ]]; then
        log_error "Input directory not found: $input_dir"
        exit 1
    fi
    
    # Find all input files
    log_info "Scanning for files in $input_dir with pattern: $FILE_PATTERN"
    input_files=()
    while IFS= read -r -d '' file; do
        input_files+=("$file")
    done < <(find "$input_dir" -name "$FILE_PATTERN" -type f -print0 | sort -z)
    
    if [[ ${#input_files[@]} -eq 0 ]]; then
        log_error "No files found matching pattern: $FILE_PATTERN"
        exit 1
    fi
    
    log_info "Found ${#input_files[@]} files to process"
    
    # Show what will be processed in dry-run mode
    if [[ "$DRY_RUN" == "true" ]]; then
        log_info "DRY RUN - Files that would be processed:"
        for file in "${input_files[@]}"; do
            output_file="${file}${OUTPUT_SUFFIX}"
            echo "  $file -> $output_file"
        done
        log_info "Would use $PARALLEL_JOBS parallel jobs"
        log_info "Filter options: $FILTER_OPTIONS"
        exit 0
    fi
    
    # Count files to skip in resume mode
    if [[ "$RESUME" == "true" ]]; then
        skip_count=0
        for file in "${input_files[@]}"; do
            output_file="${file}${OUTPUT_SUFFIX}"
            if [[ -f "$output_file" ]]; then
                ((skip_count++))
            fi
        done
        if [[ $skip_count -gt 0 ]]; then
            log_info "Resume mode: will skip $skip_count existing output files"
        fi
    fi
    
    log_info "Starting batch processing with $PARALLEL_JOBS parallel jobs"
    log_info "FST file: $fst_file"
    log_info "Filter options: $FILTER_OPTIONS"
    
    # Start time tracking
    start_time=$(date +%s)
    
    if [[ "$USE_GNU_PARALLEL" == "true" ]]; then
        # Use GNU parallel for better performance
        printf '%s\n' "${input_files[@]}" | \
        parallel -j "$PARALLEL_JOBS" --eta --bar \
            process_file "$fst_file" {} "{}${OUTPUT_SUFFIX}" "$FILTER_OPTIONS"
    else
        # Use basic parallel processing with background jobs
        job_count=0
        for file in "${input_files[@]}"; do
            output_file="${file}${OUTPUT_SUFFIX}"
            
            # Wait if we've reached max jobs
            while [[ $(jobs -r | wc -l) -ge $PARALLEL_JOBS ]]; do
                sleep 0.1
            done
            
            # Start background job
            process_file "$fst_file" "$file" "$output_file" "$FILTER_OPTIONS" &
            ((job_count++))
            
            # Progress indicator
            if [[ $((job_count % 10)) -eq 0 ]]; then
                log_info "Started $job_count/${#input_files[@]} jobs..."
            fi
        done
        
        # Wait for all jobs to complete
        log_info "Waiting for all jobs to complete..."
        wait
    fi
    
    # Calculate statistics
    end_time=$(date +%s)
    duration=$((end_time - start_time))
    
    # Count successful outputs
    success_count=0
    for file in "${input_files[@]}"; do
        output_file="${file}${OUTPUT_SUFFIX}"
        if [[ -f "$output_file" ]]; then
            ((success_count++))
        fi
    done
    
    log_success "Batch processing completed!"
    log_info "Processed: $success_count/${#input_files[@]} files"
    log_info "Duration: ${duration}s"
    if [[ $duration -gt 0 ]]; then
        rate=$((${#input_files[@]} / duration))
        log_info "Rate: ~${rate} files/second"
    fi
}

# Parse command line arguments
FST_FILE=""
INPUT_DIR=""
FILE_PATTERN="*"

while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_help
            exit 0
            ;;
        -j|--jobs)
            PARALLEL_JOBS="$2"
            shift 2
            ;;
        -o|--output-suffix)
            OUTPUT_SUFFIX="$2"
            shift 2
            ;;
        -q|--quiet)
            FILTER_OPTIONS="$FILTER_OPTIONS --quiet"
            shift
            ;;
        -s|--success)
            FILTER_OPTIONS="$FILTER_OPTIONS --success"
            shift
            ;;
        -p|--pattern)
            FILE_PATTERN="$2"
            shift 2
            ;;
        -v|--verbose)
            VERBOSE=true
            shift
            ;;
        -n|--dry-run)
            DRY_RUN=true
            shift
            ;;
        -r|--resume)
            RESUME=true
            shift
            ;;
        -*)
            log_error "Unknown option: $1"
            show_help
            exit 1
            ;;
        *)
            if [[ -z "$FST_FILE" ]]; then
                FST_FILE="$1"
            elif [[ -z "$INPUT_DIR" ]]; then
                INPUT_DIR="$1"
            else
                log_error "Too many arguments: $1"
                show_help
                exit 1
            fi
            shift
            ;;
    esac
done

# Validate required arguments
if [[ -z "$FST_FILE" ]] || [[ -z "$INPUT_DIR" ]]; then
    log_error "Missing required arguments"
    show_help
    exit 1
fi

# Check dependencies and run
check_dependencies
main "$FST_FILE" "$INPUT_DIR"