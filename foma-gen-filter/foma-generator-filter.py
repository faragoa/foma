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

class FomaGeneratorFilter:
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
    
    def run_streaming(self, fst_file, items, n, max_combinations=None):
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
                    process.stdin.flush()
                    combinations_sent += 1
                    
                    # Check if process is still alive
                    if process.poll() is not None:
                        break
                        
                except BrokenPipeError:
                    # foma_filter process ended
                    break
            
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
        
        if use_streaming:
            self.log_info("Using streaming mode for large dataset...")
            output = self.run_streaming(args.fst_file, items, args.n, args.max_combinations)
        else:
            self.log_info("Generating combinations and filtering...")
            # Generate all combinations as input string
            input_lines = list(self.generate_combinations(items, args.n, args.max_combinations))
            input_stream = '\n'.join(input_lines) + '\n'
            output = self.run_foma_filter(args.fst_file, input_stream)
        
        # Handle output
        if args.count:
            # Count mode
            result_count = len([line for line in output.strip().split('\n') if line.strip()])
            print(result_count)
            
            # Timing to stderr
            duration = time.time() - start_time
            self.log_success(f"Found {result_count} successful results in {duration:.1f}s")
        else:
            # Normal mode - output results
            print(output, end='')
            
            # Timing to stderr
            duration = time.time() - start_time
            result_count = len([line for line in output.strip().split('\n') if line.strip()])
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
    parser.add_argument('-v', '--verbose', action='store_true',
                       help='Show generation progress')
    parser.add_argument('-c', '--count', action='store_true',
                       help='Only show count of successful results')
    
    args = parser.parse_args()
    
    generator = FomaGeneratorFilter()
    generator.run(args)

if __name__ == '__main__':
    main()