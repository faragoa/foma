# Foma Generator-Filter

Tools for generating N-length combinations from items and filtering them through FST without using intermediate files.

## Overview

The `foma-generator-filter` tools generate all possible N-length combinations from items in `generatoritems.txt` and pipe them directly through `foma_filter` with `-s -q` flags for clean, successful-only output.

## Tools

### 1. `foma-generator-filter.sh` (Bash Version)
- Fast for small to medium N values (N ≤ 4)
- Simple dependencies (bash only)
- Efficient nested loop implementation

### 2. `foma-generator-filter.py` (Python Version)
- Efficient for any N value
- Streaming mode for large datasets
- Uses `itertools.product` for memory efficiency
- Better progress reporting

## Input File

**`generatoritems.txt`** contains the items to combine (Hungarian alphabet - 44 letters):
```
a
á
b
c
cs
d
dz
dzs
e
é
...
```

## Usage

### Basic Examples

```bash
# Generate all 1-character combinations
./foma-generator-filter.sh ../foma-filter/sample.foma 1

# Generate all 2-character combinations
./foma-generator-filter.py ../foma-filter/sample.foma 2

# Generate first 1000 3-character combinations
./foma-generator-filter.py ../foma-filter/sample.foma 3 --max-combinations 1000
```

### Count Mode

```bash
# Count successful results only
./foma-generator-filter.sh ../foma-filter/sample.foma 2 -c
# Output: 16

./foma-generator-filter.py ../foma-filter/sample.foma 2 --count
# Output: 16
```

### Verbose Mode

```bash
# Show generation progress
./foma-generator-filter.sh ../foma-filter/sample.foma 2 -v
./foma-generator-filter.py ../foma-filter/sample.foma 2 --verbose
```

## Performance Characteristics

### Bash Version (`foma-generator-filter.sh`)
- **Best for**: N ≤ 4, small item sets
- **Memory**: Low (generates on-demand)
- **Speed**: Very fast for small N
- **Limitations**: Becomes slow for N > 4

### Python Version (`foma-generator-filter.py`)
- **Best for**: Any N, large datasets
- **Memory**: Efficient (uses itertools)
- **Speed**: Fast for all N values
- **Features**: Streaming mode, progress tracking

## Combination Calculation

With `n` items and length `N`:
- **Total combinations**: `n^N`
- **Memory usage**: Minimal (streaming)
- **Examples with Hungarian alphabet (44 letters)**:
  - N=1: 44 combinations
  - N=2: 1,936 combinations
  - N=3: 85,184 combinations  
  - N=4: 3,748,096 combinations
- **Hungarian FST success rates**:
  - N=1: 10/44 successful (23%)
  - N=2: 175/1,936 successful (9%)
  - N=3: ~132/5,000 sample (2.6%)

## Output Format

All output goes directly to stdout (no intermediate files):

```
aa                   -> bb
ab                   -> bb
ac                   -> bc
ad                   -> bd
ae                   -> be
...
```

Only successful FST transformations are shown (due to `-s -q` flags).

## Large Dataset Handling

### For Large N Values:
```bash
# Use Python version with streaming
./foma-generator-filter.py large.foma 6 --max-combinations 100000 --verbose
```

### For Large Item Sets:
```bash
# Count mode to get statistics first
./foma-generator-filter.py model.foma 3 --count

# Then generate with limits if needed
./foma-generator-filter.py model.foma 3 --max-combinations 10000
```

## Integration Examples

### Pipeline Processing:
```bash
# Count successful combinations
count=$(./foma-generator-filter.py model.foma 3 --count)
echo "Found $count valid combinations"

# Generate and save results
./foma-generator-filter.py model.foma 3 > results.txt
```

### Batch Processing Different Lengths:
```bash
for n in {1..5}; do
    echo "Processing N=$n..."
    ./foma-generator-filter.py model.foma $n > "results_n${n}.txt"
done
```

### Performance Testing:
```bash
# Time different approaches
time ./foma-generator-filter.sh model.foma 3 -c
time ./foma-generator-filter.py model.foma 3 --count
```

## Memory and Performance

### Memory Usage:
- **Bash version**: ~10-50MB (depends on FST size)
- **Python version**: ~20-100MB (includes Python overhead)
- **foma_filter**: ~50-200MB (depends on FST complexity)

### Performance Benchmarks:
**With Hungarian alphabet (44 letters):**
- **N=1**: 44 combinations, ~0.2s
- **N=2**: 1,936 combinations, ~0.2s
- **N=3**: 85,184 combinations (limited to 5,000), ~0.3s  
- **Hungarian FST filtering**: Very effective (2-23% success rate)
- **Memory usage**: <100MB even for large N

### Scaling:
- **Linear** in number of successful results
- **Exponential** in N (nature of combinations)
- **Streaming** prevents memory issues

## Troubleshooting

### Common Issues:

1. **"foma_filter not found"**:
   - Build foma_filter: `cd ../foma-filter && make`
   - Check path in script

2. **"No items found"**:
   - Check `generatoritems.txt` exists and has content
   - Ensure no empty lines only

3. **Too many combinations**:
   - Use `--max-combinations` to limit
   - Use `--count` mode first to estimate

4. **Memory issues**:
   - Python version uses streaming for large datasets
   - Limit combinations with `--max-combinations`

### Performance Tips:

1. **Choose the right tool**:
   - Bash for N ≤ 4
   - Python for N > 4 or large datasets

2. **Use count mode** for estimation:
   ```bash
   ./foma-generator-filter.py model.foma 5 --count
   ```

3. **Limit large generations**:
   ```bash
   ./foma-generator-filter.py model.foma 6 --max-combinations 100000
   ```

## File Structure

```
foma-gen-filter/
├── generatoritems.txt           # Input items (one per line)
├── foma-generator-filter.sh     # Bash implementation  
├── foma-generator-filter.py     # Python implementation
└── README.md                    # This file
```

## Dependencies

- **foma_filter**: Built and available in `../foma-filter/`
- **libfoma**: Built and available in `../foma/`
- **Python 3**: For Python version (standard library only)
- **Bash**: For bash version

Both tools are self-contained and require no additional installations beyond the foma library and tools.

gcc -O2 -I../foma -o foma-generator-filter foma-generator-filter.c -L../foma -lfoma -lpthread

DYLD_LIBRARY_PATH=../foma  ./foma-generator-filter -f model.foma -n 3 -i generatoritems.txt -t 4 -c 10000

LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8  DYLD_LIBRARY_PATH=../foma ./foma-generator-filter -f hunfnnum.fst -n 3 -i generatoritems.txt -t 4 -c 1000000000
export   DYLD_LIBRARY_PATH=../foma 
time ./foma-generator-filter -f hunfnnum.fst -n 4 -i generatoritems.txt -c 1000000000 > genc4.txt
