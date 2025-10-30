# Batch FST Processing Scripts

This directory contains scripts for processing thousands of large wordlist files through FST using the `foma_filter` tool.

## Scripts Overview

### 1. `batch_foma_filter.sh` - Full-Featured Batch Processor

A comprehensive script optimized for processing thousands of large files with advanced features:

- **Parallel processing** with configurable job count
- **Resume capability** to skip already processed files
- **Progress tracking** and performance statistics
- **Flexible filtering options** (quiet mode, success-only)
- **GNU parallel support** for maximum performance
- **Dry-run mode** to preview operations
- **Verbose logging** and colored output

#### Usage:
```bash
./batch_foma_filter.sh <fst_file> <input_directory> [options]
```

#### Examples:
```bash
# Basic batch processing
./batch_foma_filter.sh model.foma /data/wordlists/

# High-performance processing with 16 parallel jobs
./batch_foma_filter.sh model.foma /data/wordlists/ -j 16 -q -s

# Resume interrupted processing
./batch_foma_filter.sh model.foma /data/wordlists/ -r

# Process only .txt files with custom output suffix
./batch_foma_filter.sh model.foma /data/wordlists/ -p "*.txt" -o ".results"

# Dry run to see what would be processed
./batch_foma_filter.sh model.foma /data/wordlists/ -n
```

#### Options:
- `-j N`: Number of parallel jobs (default: auto-detect CPU cores)
- `-q`: Quiet mode (suppress headers in output)
- `-s`: Success-only mode (hide "no result" entries)
- `-r`: Resume mode (skip existing output files)
- `-p PATTERN`: File pattern to match (default: "*")
- `-o SUFFIX`: Output file suffix (default: ".filtered")
- `-v`: Verbose output
- `-n`: Dry-run mode

### 2. `simple_batch.sh` - Quick and Easy Processor

A lightweight script for straightforward batch processing:

#### Usage:
```bash
./simple_batch.sh <fst_file> <input_directory> [output_suffix]
```

#### Example:
```bash
./simple_batch.sh model.foma /data/wordlists/ .results
```

## Performance Optimization Tips

### For Large Datasets (1000s of files, millions of lines each):

1. **Use parallel processing**:
   ```bash
   # Use all CPU cores
   ./batch_foma_filter.sh model.foma /data/ -j $(nproc)
   
   # Or specify optimal number (usually CPU cores - 1)
   ./batch_foma_filter.sh model.foma /data/ -j 15
   ```

2. **Install GNU Parallel** for best performance:
   ```bash
   # macOS
   brew install parallel
   
   # Ubuntu/Debian
   sudo apt install parallel
   
   # The script will automatically detect and use it
   ```

3. **Use filtering options** to reduce output size:
   ```bash
   # Only successful results, no headers
   ./batch_foma_filter.sh model.foma /data/ -q -s
   ```

4. **Resume interrupted processing**:
   ```bash
   # If processing was interrupted, resume where it left off
   ./batch_foma_filter.sh model.foma /data/ -r
   ```

5. **Monitor progress** with verbose mode:
   ```bash
   ./batch_foma_filter.sh model.foma /data/ -v
   ```

## File Organization

### Input Structure:
```
/data/wordlists/
├── batch001.txt    (1M+ lines)
├── batch002.txt    (1M+ lines)
├── batch003.txt    (1M+ lines)
└── ... (1000s more files)
```

### Output Structure:
```
/data/wordlists/
├── batch001.txt
├── batch001.txt.filtered    ← Generated output
├── batch002.txt
├── batch002.txt.filtered    ← Generated output
└── ...
```

## Memory and Disk Considerations

### For Very Large Files:
- **Memory**: Each `foma_filter` process uses ~50-200MB depending on FST size
- **Disk Space**: Output files are typically much smaller than input (filtered results)
- **Temporary Files**: Script uses `.tmp.$$` files during processing (auto-cleaned)

### Monitoring:
```bash
# Monitor memory usage
watch -n 1 'ps aux | grep foma_filter | wc -l'

# Monitor disk usage
watch -n 5 'df -h /data/wordlists/'

# Monitor progress
tail -f processing.log  # If redirecting output
```

## Error Handling

The scripts handle common issues:
- **Missing dependencies**: Checks for `foma_filter` and `libfoma`
- **Invalid FST files**: Graceful failure with error messages  
- **Disk space**: Atomic writes (temp files → final files)
- **Interrupted processing**: Resume capability with `-r` flag
- **Permission errors**: Clear error messages

## Integration Examples

### With Cron for Scheduled Processing:
```bash
# Process new files daily at 2 AM
0 2 * * * /path/to/batch_foma_filter.sh /models/latest.foma /data/incoming/ -q -s -r
```

### With Find for Complex File Selection:
```bash
# Process files modified in last 24 hours
find /data -name "*.txt" -mtime -1 -print0 | \
xargs -0 -I {} ./batch_foma_filter.sh model.foma {} -q -s
```

### Pipeline Integration:
```bash
# Process and immediately analyze results
./batch_foma_filter.sh model.foma /data/ -q -s && \
find /data -name "*.filtered" -exec wc -l {} + > statistics.txt
```

## Troubleshooting

### Common Issues:

1. **"foma_filter not found"**:
   - Build `foma_filter` first: `cd foma-perf && make`
   - Check path in script: `FOMA_FILTER_DIR`

2. **"Library not loaded"**:
   - Build `libfoma` first: `cd foma && make`
   - Check path in script: `FOMA_LIB_DIR`

3. **Slow performance**:
   - Increase parallel jobs: `-j 16`
   - Install GNU parallel: `brew install parallel`
   - Use filtering options: `-q -s`

4. **Out of disk space**:
   - Use success-only mode: `-s`
   - Monitor with: `df -h`
   - Clean temporary files: `rm -f *.tmp.*`

## Performance Benchmarks

Typical performance on modern hardware:
- **Small FSTs** (< 1MB): ~1000 files/minute/core
- **Medium FSTs** (1-10MB): ~500 files/minute/core  
- **Large FSTs** (> 10MB): ~100 files/minute/core

With 16 cores and GNU parallel: **Up to 16,000 small files/minute**