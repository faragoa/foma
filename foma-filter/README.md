# Foma Filter

This directory contains a filtering and analysis tool for the foma finite-state library.

## Overview

The `foma_filter` program loads a compiled FST (finite-state transducer) file and processes a wordlist through it, with options for filtering results and measuring performance metrics.

## Building

```bash
# Build the filter tool
make all

# Or build with samples
make samples  # Creates sample FST and wordlist
make all
```

## Usage

```bash
# Basic usage
DYLD_LIBRARY_PATH=../foma ./foma_filter <fst_file> <wordlist_file>

# Quiet mode (suppress headers and statistics)
DYLD_LIBRARY_PATH=../foma ./foma_filter <fst_file> <wordlist_file> -q
DYLD_LIBRARY_PATH=../foma ./foma_filter <fst_file> <wordlist_file> --quiet

# Success-only mode (hide "no result" entries)
DYLD_LIBRARY_PATH=../foma ./foma_filter <fst_file> <wordlist_file> -s
DYLD_LIBRARY_PATH=../foma ./foma_filter <fst_file> <wordlist_file> --success

# Combine options (quiet + success-only)
DYLD_LIBRARY_PATH=../foma ./foma_filter <fst_file> <wordlist_file> -q -s
DYLD_LIBRARY_PATH=../foma ./foma_filter <fst_file> <wordlist_file> --quiet --success

# Example with sample files
DYLD_LIBRARY_PATH=../foma ./foma_filter sample.foma sample_words.txt

# Quiet mode example (only shows input/output pairs)
DYLD_LIBRARY_PATH=../foma ./foma_filter sample.foma sample_words.txt -q

# Success-only example (filters out failed transformations)
DYLD_LIBRARY_PATH=../foma ./foma_filter hunfnnum.fst wordlist.txt -s
```

## Input Files

### FST File
- Must be a compiled foma binary file (`.foma` extension)
- Create using the foma command-line tool:
  ```bash
  echo 'define mynet [a -> b];' | foma -f -
  save stack mynet.foma
  ```

### Wordlist File
- Plain text file with one word per line
- Words will be processed through the FST
- Empty lines are ignored
- Whitespace is automatically trimmed

## Output

The program will show:
1. **Loading information**: FST file loading time
2. **Processing results**: Input words and their FST outputs
3. **Performance statistics**:
   - Total words processed
   - Success rate (words that produced output)
   - Total processing time
   - Average time per word
   - Words processed per second

## Example Output

```
=== Foma Performance Test ===
Library version: 0.10.0alpha
FST file: sample.foma
Wordlist file: sample_words.txt
=============================

Loading FST from sample.foma...
FST loaded successfully in 15.23 ms
Apply handle initialized

Processing wordlist...
Input                -> Output
----------------------------------------
apple                -> bpple
banana               -> bbnbnb
cat                  -> cbt
dog                  -> dog
elephant             -> elephbnt

=== Performance Statistics ===
Total words processed: 10
Successful applications: 8 (80.0%)
Total processing time: 45.67 ms
Average time per word: 4.567 ms
Total apply time: 12.34 ms
Average apply time: 1.234 ms
Processing rate: 219.0 words/second

Test completed successfully!
```

### Quiet Mode Output

When using `-q` or `--quiet`, only the input/output pairs are shown:

```
apple                -> bpple
banana               -> bbnbnb
cat                  -> cbt
dog                  -> dog
elephant             -> elephbnt
```

### Success-Only Mode Output

When using `-s` or `--success`, only successful transformations are shown:

```
dog                  -> dog+Noun+Nom (up)
```

### Combined Mode Output

Using both `-q` and `-s` together gives the cleanest output:

```bash
DYLD_LIBRARY_PATH=../foma ./foma_filter hunfnnum.fst wordlist.txt -q -s
```

Output:
```
dog                  -> dog+Noun+Nom (up)
```

These modes are ideal for:
- **Quiet mode**: Batch processing, piping results, focusing on transformations, script integration
- **Success filtering**: Extracting only valid transformations, reducing noise from failed attempts
- **Combined**: Clean data extraction for further processing or analysis

## Features

- **Dual application**: Tries both `apply_down` (surface→underlying) and `apply_up` (underlying→surface)
- **Performance measurement**: Detailed timing statistics
- **Quiet mode**: Use `-q` or `--quiet` to suppress headers and statistics (useful for batch processing)
- **Success filtering**: Use `-s` or `--success` to only show successful transformations (hide "no result" entries)
- **Combinable options**: Mix quiet mode and success filtering for clean, filtered output
- **Error handling**: Graceful handling of missing files or invalid FSTs
- **Memory management**: Proper cleanup of foma resources

## Makefile Targets

- `make all` - Build the performance test
- `make samples` - Create sample FST and wordlist files  
- `make test` - Show usage instructions
- `make clean` - Remove build artifacts
- `make help` - Show available targets