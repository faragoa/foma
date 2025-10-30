#!/usr/bin/env python3

"""
foma-generator-filter - Generate N-long units and filter through FST
Generates combinations from generatoritems.txt and pipes directly to foma_filter
More efficient for large N values and large datasets
"""

import sys
import os
import subprocess
import itertools
import time
import argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

class FomaGeneratorFilter:
    def __init__(self):
        self.script_dir = Path(__file__).parent.absolute()
        self.foma_filter_dir = self.script_dir.parent / "foma-filter"
        self.foma_lib_dir = self.script_dir.parent / "foma"
        self.generator_items_file = self.script_dir / "generatoritems.txt"
        self.logfile = None

    def set_logfile(self, logfile_path):
        self.logfile = open(logfile_path, 'a', encoding='utf-8')

    def log_to_file(self, msg):
        if self.logfile:
            timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
            self.logfile.write(f"[{timestamp}] {msg}\n")
            self.logfile.flush()
    def chunked_iterable(self, iterable, size):
        """Yield successive chunks from iterable of given size."""
        chunk = []
        for item in iterable:
            chunk.append(item)
            if len(chunk) == size:
                yield chunk
                chunk = []
        if chunk:
            yield chunk

    def run_foma_filter_job(self, fst_file, input_lines, job_id=None, total_jobs=None, start_time=None, chunk_size=None, total_combinations=None):
        """Run foma_filter for a chunk of input lines, with logging."""
        foma_filter_path = self.foma_filter_dir / "foma_filter"
        env = os.environ.copy()
        env['DYLD_LIBRARY_PATH'] = str(self.foma_lib_dir)
        env['LD_LIBRARY_PATH'] = str(self.foma_lib_dir)
        cmd = [str(foma_filter_path), fst_file, "/dev/stdin", "-q", "-s"]
        chunk_start = (job_id * chunk_size) if (job_id is not None and chunk_size is not None) else None
        chunk_end = chunk_start + len(input_lines) if chunk_start is not None else None
        self.log_to_file(f"Job {job_id+1}/{total_jobs} started: lines {chunk_start}-{chunk_end}")
        try:
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env
            )
            input_stream = '\n'.join(input_lines) + '\n'
            t0 = time.time()
            stdout, stderr = process.communicate(input_stream)
            t1 = time.time()
            elapsed = t1 - t0
            self.log_to_file(f"Job {job_id+1}/{total_jobs} finished in {elapsed:.2f}s: lines {chunk_start}-{chunk_end}")
            if process.returncode != 0:
                self.log_error(f"foma_filter failed: {stderr}")
                return ''
            # Estimate remaining time if this is one of the first jobs
            if job_id == 0 and total_jobs and start_time:
                est_total = elapsed * total_jobs
                est_left = est_total - elapsed
                self.log_to_file(f"Estimated total run time: {est_total:.1f}s, remaining: {est_left:.1f}s")
            return stdout
        except Exception as e:
            self.log_error(f"Error running foma_filter: {e}")
            return ''

    def run_job_pool(self, fst_file, items, n, max_combinations=None, pool_size=2, chunk_size=10000, logfile_path=None):
        """Run foma_filter in parallel using a job pool, printing each chunk as soon as it's ready, with logging."""
        self.log_info(f"Using job pool with {pool_size} workers, chunk size {chunk_size}")
        combinations = self.generate_combinations(items, n, max_combinations)
        chunks = list(self.chunked_iterable(combinations, chunk_size))
        total_jobs = len(chunks)
        start_time = time.time()
        with ThreadPoolExecutor(max_workers=pool_size) as executor:
            futures = []
            for job_id, chunk in enumerate(chunks):
                futures.append(executor.submit(self.run_foma_filter_job, fst_file, chunk, job_id, total_jobs, start_time, chunk_size, max_combinations))
            for future in as_completed(futures):
                result = future.result()
                if result:
                    print(result, end='')
                    sys.stdout.flush()
        # No need to return results, output is printed incrementally
        return ''
    def __init__(self):
        self.script_dir = Path(__file__).parent.absolute()
        self.foma_filter_dir = self.script_dir.parent / "foma-filter"
        self.foma_lib_dir = self.script_dir.parent / "foma"
        self.generator_items_file = self.script_dir / "generatoritems.txt"
        
    def log_info(self, msg):
        print(f"\033[0;34m[INFO]\033[0m {msg}", file=sys.stderr)
    
    def log_success(self, msg):
        print(f"\033[0;32m[SUCCESS]\033[0m {msg}", file=sys.stderr)
    
    def log_error(self, msg):
        print(f"\033[0;31m[ERROR]\033[0m {msg}", file=sys.stderr)
    
    def log_verbose(self, msg):
        if self.verbose:
            print(f"[VERBOSE] {msg}", file=sys.stderr)
    
    def check_dependencies(self):
        """Check if required files exist"""
        if not self.generator_items_file.exists():
            self.log_error(f"Generator items file not found: {self.generator_items_file}")
            sys.exit(1)
            
        foma_filter_path = self.foma_filter_dir / "foma_filter"
        if not foma_filter_path.exists():
            self.log_error(f"foma_filter not found at {foma_filter_path}")
            self.log_error("Please build foma_filter first")
            sys.exit(1)
            
        # Check for libfoma
        libfoma_dylib = self.foma_lib_dir / "libfoma.dylib"
        libfoma_so = self.foma_lib_dir / "libfoma.so"
        if not (libfoma_dylib.exists() or libfoma_so.exists()):
            self.log_error(f"libfoma not found at {self.foma_lib_dir}")
            self.log_error("Please build libfoma first")
            sys.exit(1)
    
    def load_items(self):
        """Load and clean items from generator file"""
        items = []
        try:
            with open(self.generator_items_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:  # Skip empty lines
                        items.append(line)
        except Exception as e:
            self.log_error(f"Error reading {self.generator_items_file}: {e}")
            sys.exit(1)
            
        self.log_verbose(f"Found {len(items)} items: {items}")
        return items
    
    def generate_combinations(self, items, n, max_combinations=None):
        """Generate N-length combinations efficiently"""
        # Calculate total possible combinations
        total_combinations = len(items) ** n
        self.log_verbose(f"Total possible {n}-length combinations: {total_combinations}")
        
        # Use itertools.product for efficient generation
        combinations_iter = itertools.product(items, repeat=n)
        
        # Apply limit if specified
        if max_combinations and max_combinations < total_combinations:
            combinations_iter = itertools.islice(combinations_iter, max_combinations)
            self.log_verbose(f"Limiting to first {max_combinations} combinations")
        
        # Generate combinations as strings
        count = 0
        for combo in combinations_iter:
            yield ''.join(combo)
            count += 1
            
            # Progress indicator for large generations
            if count % 10000 == 0:
                self.log_verbose(f"Generated {count} combinations...")
                
        self.log_verbose(f"Generated {count} total combinations")
    
    def run_foma_filter(self, fst_file, input_stream):
        """Run foma_filter with the given input stream"""
        foma_filter_path = self.foma_filter_dir / "foma_filter"
        
        # Set up environment
        env = os.environ.copy()
        env['DYLD_LIBRARY_PATH'] = str(self.foma_lib_dir)
        env['LD_LIBRARY_PATH'] = str(self.foma_lib_dir)
        
        # Run foma_filter with quiet and success-only flags
        cmd = [str(foma_filter_path), fst_file, "/dev/stdin", "-q", "-s"]
        
        try:
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env
            )
            
            # Send input and get output
            stdout, stderr = process.communicate(input_stream)
            
            if process.returncode != 0:
                self.log_error(f"foma_filter failed: {stderr}")
                sys.exit(1)
                
            return stdout
            
        except Exception as e:
            self.log_error(f"Error running foma_filter: {e}")
            sys.exit(1)
    
    def run_streaming(self, fst_file, items, n, max_combinations=None, flush_interval=10000):
        """Run with streaming - more memory efficient for large datasets"""
        foma_filter_path = self.foma_filter_dir / "foma_filter"

        # Set up environment
        env = os.environ.copy()
        env['DYLD_LIBRARY_PATH'] = str(self.foma_lib_dir)
        env['LD_LIBRARY_PATH'] = str(self.foma_lib_dir)

        # Start foma_filter process
        cmd = [str(foma_filter_path), fst_file, "/dev/stdin", "-q", "-s"]

        try:
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
                bufsize=1  # Line buffered
            )

            # Generate and send combinations in real-time
            combinations_sent = 0

            for combination in self.generate_combinations(items, n, max_combinations):
                try:
                    process.stdin.write(combination + '\n')
                    combinations_sent += 1

                    # Flush every flush_interval lines
                    if combinations_sent % flush_interval == 0:
                        process.stdin.flush()

                    # Check if process is still alive
                    if process.poll() is not None:
                        break

                except BrokenPipeError:
                    # foma_filter process ended
                    break

            # Final flush to ensure all data is sent
            process.stdin.flush()
            # Close stdin and wait for completion
            process.stdin.close()
            stdout, stderr = process.communicate()

            if process.returncode != 0:
                self.log_error(f"foma_filter failed: {stderr}")
                sys.exit(1)

            self.log_verbose(f"Sent {combinations_sent} combinations to foma_filter")
            return stdout

        except Exception as e:
            self.log_error(f"Error running streaming foma_filter: {e}")
            sys.exit(1)
    
    def run(self, args):
        """Main run method"""
        self.verbose = args.verbose
        
        # Validate inputs
        if not os.path.exists(args.fst_file):
            self.log_error(f"FST file not found: {args.fst_file}")
            sys.exit(1)
            
        if args.n < 1:
            self.log_error(f"N must be positive, got: {args.n}")
            sys.exit(1)
            
        if args.max_combinations is not None and args.max_combinations < 1:
            self.log_error(f"max_combinations must be positive, got: {args.max_combinations}")
            sys.exit(1)
        
        # Check dependencies
        self.check_dependencies()
        
        # Load items
        items = self.load_items()
        if not items:
            self.log_error("No items found in generator file")
            sys.exit(1)
        
        # Log info
        self.log_info(f"Generating {args.n}-length combinations from {self.generator_items_file}")
        self.log_info(f"FST file: {args.fst_file}")
        if args.max_combinations:
            self.log_info(f"Maximum combinations: {args.max_combinations}")
        
        # Start timing
        start_time = time.time()
        
        # Decide on processing method based on expected size
        total_combinations = len(items) ** args.n
        if args.max_combinations:
            total_combinations = min(total_combinations, args.max_combinations)
            
        # For very large datasets, use streaming
        use_streaming = total_combinations > 100000

        # Use job pool if requested
        use_job_pool = hasattr(args, 'job_pool') and args.job_pool > 0
        pool_size = args.job_pool if use_job_pool else 0
        chunk_size = args.chunk_size if hasattr(args, 'chunk_size') and args.chunk_size else 10000
        logfile_path = args.logfile if hasattr(args, 'logfile') and args.logfile else None
        if logfile_path:
            self.set_logfile(logfile_path)

        if use_job_pool:
            # Print each chunk as it is ready, with logging
            self.run_job_pool(args.fst_file, items, args.n, args.max_combinations, pool_size=pool_size, chunk_size=chunk_size, logfile_path=logfile_path)
            output = ''
        elif use_streaming:
            self.log_info("Using streaming mode for large dataset...")
            flush_interval = args.flush_interval if hasattr(args, 'flush_interval') and args.flush_interval else 10000
            output = self.run_streaming(args.fst_file, items, args.n, args.max_combinations, flush_interval=flush_interval)
        else:
            self.log_info("Generating combinations and filtering...")
            # Generate all combinations as input string
            input_lines = list(self.generate_combinations(items, args.n, args.max_combinations))
            input_stream = '\n'.join(input_lines) + '\n'
            output = self.run_foma_filter(args.fst_file, input_stream)

        # Handle output
        if args.count:
            # Count mode
            if output:
                result_count = len([line for line in output.strip().split('\n') if line.strip()])
                print(result_count)
            # Timing to stderr
            duration = time.time() - start_time
            self.log_success(f"Found {result_count if output else '?'} successful results in {duration:.1f}s")
        else:
            if output:
                print(output, end='')
            # Timing to stderr
            duration = time.time() - start_time
            if output:
                result_count = len([line for line in output.strip().split('\n') if line.strip()])
            else:
                result_count = '?'
            self.log_success(f"Completed {result_count} results in {duration:.1f}s")

def main():
    
    parser = argparse.ArgumentParser(
        description="Generate N-long units from generatoritems.txt and filter through FST",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate all 2-character combinations and filter
  %(prog)s model.foma 2
  
  # Generate first 1000 3-character combinations  
  %(prog)s model.foma 3 --max-combinations 1000
  
  # Count successful 1-character results
  %(prog)s model.foma 1 --count
  
  # Verbose mode with 4-character combinations
  %(prog)s model.foma 4 --verbose
        """
    )
    
    parser.add_argument('fst_file', help='Path to FST binary file (.foma)')
    parser.add_argument('n', type=int, help='Length of generated combinations')
    parser.add_argument('--max-combinations', type=int, 
                       help='Maximum number of combinations to generate')
    parser.add_argument('--flush-interval', type=int, default=10000,
                       help='Flush output to foma_filter every N lines in streaming mode (default: 10000)')
    parser.add_argument('--job-pool', type=int, default=0,
                       help='Number of parallel foma_filter jobs to use (0=disable, default: 0)')
    parser.add_argument('--chunk-size', type=int, default=10000,
                       help='Number of lines per foma_filter job in job pool mode (default: 10000)')
    parser.add_argument('-v', '--verbose', action='store_true',
                       help='Show generation progress')
    parser.add_argument('-c', '--count', action='store_true',
                       help='Only show count of successful results')
    parser.add_argument('--logfile', type=str, default=None,
                       help='Path to log file for job pool progress logging')
    
    args = parser.parse_args()
    
    generator = FomaGeneratorFilter()
    generator.run(args)

if __name__ == '__main__':
    main()