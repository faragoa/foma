#!/bin/bash

# foma-generator-filter - Generate N-long units from items and filter through FST
# Generates combinations from generatoritems.txt and pipes directly to foma_filter
# Usage: ./foma-generator-filter.sh <fst_file> <N> [max_combinations]

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FOMA_FILTER_DIR="${SCRIPT_DIR}/../foma-filter"
FOMA_LIB_DIR="${SCRIPT_DIR}/../foma"
GENERATOR_ITEMS_FILE="${SCRIPT_DIR}/generatoritems.txt"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Help function
show_help() {
    echo "Usage: $0 <fst_file> <N> [max_combinations] [options]"
    echo ""
    echo "Generate N-long units from generatoritems.txt and filter through FST"
    echo ""
    echo "Arguments:"
    echo "  fst_file         Path to the FST binary file (.foma)"
    echo "  N               Length of generated combinations (1, 2, 3, etc.)"
    echo "  max_combinations Maximum number of combinations to generate (optional)"
    echo ""
    echo "Options:"
    echo "  -v, --verbose   Show generation progress"
    echo "  -c, --count     Only show count of successful results"
    echo "  -h, --help      Show this help message"
    echo ""
    echo "Examples:"
    echo "  # Generate all 2-character combinations and filter"
    echo "  $0 model.foma 2"
    echo ""
    echo "  # Generate first 1000 3-character combinations"
    echo "  $0 model.foma 3 1000"
    echo ""
    echo "  # Count successful 1-character results"
    echo "  $0 model.foma 1 -c"
    echo ""
    echo "Input file: $GENERATOR_ITEMS_FILE"
}

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1" >&2
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1" >&2
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1" >&2
}

log_verbose() {
    if [[ "$VERBOSE" == "true" ]]; then
        echo -e "${NC}[VERBOSE] $1" >&2
    fi
}

# Check dependencies
check_dependencies() {
    if [[ ! -f "$GENERATOR_ITEMS_FILE" ]]; then
        log_error "Generator items file not found: $GENERATOR_ITEMS_FILE"
        exit 1
    fi
    
    if [[ ! -f "$FOMA_FILTER_DIR/foma_filter" ]]; then
        log_error "foma_filter not found at $FOMA_FILTER_DIR/foma_filter"
        log_error "Please build foma_filter first"
        exit 1
    fi
    
    if [[ ! -f "$FOMA_LIB_DIR/libfoma.dylib" ]] && [[ ! -f "$FOMA_LIB_DIR/libfoma.so" ]]; then
        log_error "libfoma not found at $FOMA_LIB_DIR"
        log_error "Please build libfoma first"
        exit 1
    fi
}

# Generate N-length combinations
generate_combinations() {
    local n=$1
    local max_combinations=$2
    local items_file="$3"
    
    log_verbose "Reading items from $items_file"
    
    # Read items into array, removing empty lines and whitespace
    local items=()
    while IFS= read -r line; do
        line=$(echo "$line" | tr -d '[:space:]')
        if [[ -n "$line" ]]; then
            items+=("$line")
        fi
    done < "$items_file"
    
    local num_items=${#items[@]}
    log_verbose "Found $num_items items: ${items[*]}"
    
    if [[ $num_items -eq 0 ]]; then
        log_error "No items found in $items_file"
        exit 1
    fi
    
    # Calculate total possible combinations
    local total_combinations=$((num_items ** n))
    log_verbose "Total possible ${n}-length combinations: $total_combinations"
    
    # Limit combinations if specified
    local combinations_to_generate=$total_combinations
    if [[ -n "$max_combinations" ]] && [[ $max_combinations -lt $total_combinations ]]; then
        combinations_to_generate=$max_combinations
        log_verbose "Limiting to first $combinations_to_generate combinations"
    fi
    
    # Generate combinations using nested loops approach for efficiency
    local count=0
    
    if [[ $n -eq 1 ]]; then
        # Single character combinations
        for item in "${items[@]}"; do
            echo "$item"
            ((count++))
            if [[ -n "$max_combinations" ]] && [[ $count -ge $max_combinations ]]; then
                break
            fi
        done
    elif [[ $n -eq 2 ]]; then
        # Two character combinations
        for item1 in "${items[@]}"; do
            for item2 in "${items[@]}"; do
                echo "$item1$item2"
                ((count++))
                if [[ -n "$max_combinations" ]] && [[ $count -ge $max_combinations ]]; then
                    break 2
                fi
            done
        done
    elif [[ $n -eq 3 ]]; then
        # Three character combinations
        for item1 in "${items[@]}"; do
            for item2 in "${items[@]}"; do
                for item3 in "${items[@]}"; do
                    echo "$item1$item2$item3"
                    ((count++))
                    if [[ -n "$max_combinations" ]] && [[ $count -ge $max_combinations ]]; then
                        break 3
                    fi
                done
            done
        done
    elif [[ $n -eq 4 ]]; then
        # Four character combinations
        for item1 in "${items[@]}"; do
            for item2 in "${items[@]}"; do
                for item3 in "${items[@]}"; do
                    for item4 in "${items[@]}"; do
                        echo "$item1$item2$item3$item4"
                        ((count++))
                        if [[ -n "$max_combinations" ]] && [[ $count -ge $max_combinations ]]; then
                            break 4
                        fi
                    done
                done
            done
        done
    else
        # For N > 4, use recursive approach (slower but handles any N)
        generate_recursive "" $n "${items[@]}"
    fi
    
    log_verbose "Generated $count combinations"
}

# Recursive generation for N > 4
generate_recursive() {
    local prefix="$1"
    local remaining_length=$2
    shift 2
    local items=("$@")
    
    if [[ $remaining_length -eq 0 ]]; then
        echo "$prefix"
        return
    fi
    
    for item in "${items[@]}"; do
        generate_recursive "$prefix$item" $((remaining_length - 1)) "${items[@]}"
    done
}

# Main processing function
main() {
    local fst_file="$1"
    local n="$2"
    local max_combinations="$3"
    
    # Validate FST file
    if [[ ! -f "$fst_file" ]]; then
        log_error "FST file not found: $fst_file"
        exit 1
    fi
    
    # Validate N
    if ! [[ "$n" =~ ^[1-9][0-9]*$ ]]; then
        log_error "N must be a positive integer, got: $n"
        exit 1
    fi
    
    # Validate max_combinations if provided
    if [[ -n "$max_combinations" ]] && ! [[ "$max_combinations" =~ ^[1-9][0-9]*$ ]]; then
        log_error "max_combinations must be a positive integer, got: $max_combinations"
        exit 1
    fi
    
    log_info "Generating ${n}-length combinations from $GENERATOR_ITEMS_FILE"
    log_info "FST file: $fst_file"
    if [[ -n "$max_combinations" ]]; then
        log_info "Maximum combinations: $max_combinations"
    fi
    
    # Set library path for foma_filter
    export DYLD_LIBRARY_PATH="$FOMA_LIB_DIR"
    export LD_LIBRARY_PATH="$FOMA_LIB_DIR"
    
    # Start timing
    start_time=$(date +%s)
    
    if [[ "$COUNT_ONLY" == "true" ]]; then
        # Count mode: just count successful results
        local count=$(generate_combinations "$n" "$max_combinations" "$GENERATOR_ITEMS_FILE" | \
                     "$FOMA_FILTER_DIR/foma_filter" "$fst_file" /dev/stdin -q -s | wc -l)
        
        echo "$count"
        
        # Show timing info to stderr
        end_time=$(date +%s)
        duration=$((end_time - start_time))
        log_success "Found $count successful results in ${duration}s"
    else
        # Normal mode: show all successful results
        log_info "Generating and filtering..."
        
        # Use process substitution to pipe generated combinations directly to foma_filter
        # This avoids creating any temporary files
        generate_combinations "$n" "$max_combinations" "$GENERATOR_ITEMS_FILE" | \
        "$FOMA_FILTER_DIR/foma_filter" "$fst_file" /dev/stdin -q -s
        
        # Show timing info to stderr
        end_time=$(date +%s)
        duration=$((end_time - start_time))
        log_success "Completed in ${duration}s"
    fi
}

# Parse command line arguments
FST_FILE=""
N=""
MAX_COMBINATIONS=""
VERBOSE=false
COUNT_ONLY=false

while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_help
            exit 0
            ;;
        -v|--verbose)
            VERBOSE=true
            shift
            ;;
        -c|--count)
            COUNT_ONLY=true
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
            elif [[ -z "$N" ]]; then
                N="$1"
            elif [[ -z "$MAX_COMBINATIONS" ]]; then
                MAX_COMBINATIONS="$1"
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
if [[ -z "$FST_FILE" ]] || [[ -z "$N" ]]; then
    log_error "Missing required arguments"
    show_help
    exit 1
fi

# Check dependencies and run
check_dependencies
main "$FST_FILE" "$N" "$MAX_COMBINATIONS"