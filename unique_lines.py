#!/usr/bin/env python3

import argparse
import os
import tempfile
import shutil
import hashlib
import tkinter as tk
from tkinter import filedialog
from tqdm import tqdm

def browse_file(title="Select a file"):
    """Open a file dialog and return the selected file path."""
    try:
        root = tk.Tk()
        root.withdraw()  # Hide the main window
        file_path = filedialog.askopenfilename(title=title)
        return file_path
    except Exception as e:
        print(f"Error opening file dialog: {e}")
        return input(f"{title} (enter path manually): ")

def browse_save_file(title="Save as"):
    """Open a save file dialog and return the selected file path."""
    try:
        root = tk.Tk()
        root.withdraw()  # Hide the main window
        file_path = filedialog.asksaveasfilename(title=title, defaultextension=".txt",
                                               filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        return file_path
    except Exception as e:
        print(f"Error opening save dialog: {e}")
        return input(f"{title} (enter path manually): ")

def browse_directory(title="Select a directory"):
    """Open a directory dialog and return the selected directory path."""
    try:
        root = tk.Tk()
        root.withdraw()  # Hide the main window
        dir_path = filedialog.askdirectory(title=title)
        if dir_path:  # If a directory was selected
            return dir_path
        else:  # If dialog was canceled
            print("Directory selection dialog was canceled or failed")
            return input(f"{title} (enter path manually): ")
    except Exception as e:
        print(f"Error opening directory dialog: {e}")
        return input(f"{title} (enter path manually): ")

def get_line_hash(line):
    """Generate a hash for a line."""
    return hashlib.md5(line.encode('utf-8')).hexdigest()

def chunk_file_by_hash(file_path, temp_dir, chunk_size=10000):
    """
    Split file into multiple sorted chunk files based on hash prefixes.
    Returns the number of buckets created.
    """
    os.makedirs(temp_dir, exist_ok=True)
    buckets = {}
    total_size = os.path.getsize(file_path)
    processed_bytes = 0
    
    with tqdm(total=total_size, desc=f"Chunking {os.path.basename(file_path)}", unit="B", unit_scale=True) as pbar:
        with open(file_path, 'r', encoding='utf-8', errors='replace') as file:
            for line in file:
                line = line.rstrip('\n')
                line_hash = get_line_hash(line)
                # Use first two characters of hash as bucket identifier
                bucket_id = line_hash[:2]
                
                if bucket_id not in buckets:
                    buckets[bucket_id] = open(os.path.join(temp_dir, f"chunk_{bucket_id}.txt"), 'w', encoding='utf-8')
                
                buckets[bucket_id].write(f"{line_hash}\t{line}\n")
                
                # Update progress bar
                processed_bytes += len(line.encode('utf-8')) + 1
                if processed_bytes >= chunk_size:
                    pbar.update(processed_bytes)
                    processed_bytes = 0
            
            # Update remaining bytes
            if processed_bytes > 0:
                pbar.update(processed_bytes)
    
    # Close all bucket files
    for bucket_file in buckets.values():
        bucket_file.close()
    
    # Sort each bucket file
    with tqdm(total=len(buckets), desc="Sorting chunk files", unit="file") as pbar:
        for bucket_id in buckets:
            bucket_path = os.path.join(temp_dir, f"chunk_{bucket_id}.txt")
            sort_file(bucket_path)
            pbar.update(1)
    
    return len(buckets)

def sort_file(file_path):
    """Sort a file by the hash in the first column."""
    with open(file_path, 'r', encoding='utf-8') as file:
        lines = file.readlines()
    
    lines.sort()  # Lines are sorted by hash naturally since hash is the first column
    
    with open(file_path, 'w', encoding='utf-8') as file:
        file.writelines(lines)

def find_unique_lines_disk_based(first_file, second_file, output_file, temp_dir=None):
    """
    Compare files using a disk-based approach to minimize memory usage.
    Optional temp_dir parameter allows specifying where temporary files are created.
    """
    print("Starting disk-based comparison...")
    
    # Create temporary directories
    if temp_dir:
        # Use specified temp directory
        os.makedirs(temp_dir, exist_ok=True)
        first_temp_dir = os.path.join(temp_dir, "file1_temp")
        second_temp_dir = os.path.join(temp_dir, "file2_temp")
        os.makedirs(first_temp_dir, exist_ok=True)
        os.makedirs(second_temp_dir, exist_ok=True)
        print(f"Using custom temporary directory: {temp_dir}")
    else:
        # Use system default temp location
        first_temp_dir = tempfile.mkdtemp(prefix="file1_")
        second_temp_dir = tempfile.mkdtemp(prefix="file2_")
        print(f"Using system temporary directory")
    
    try:
        # Chunk both files
        print("Processing first file...")
        first_buckets = chunk_file_by_hash(first_file, first_temp_dir)
        print(f"Created {first_buckets} chunk files for first file")
        
        print("Processing second file...")
        second_buckets = chunk_file_by_hash(second_file, second_temp_dir)
        print(f"Created {second_buckets} chunk files for second file")
        
        # Compare chunks and write unique lines
        print(f"Comparing chunks and writing unique lines to {output_file}...")
        unique_count = 0
        total_count = 0
        
        with open(output_file, 'w', encoding='utf-8') as out_file:
            # For each possible bucket ID (00-ff in hex)
            for i in range(256):
                bucket_id = format(i, '02x')
                first_chunk_path = os.path.join(first_temp_dir, f"chunk_{bucket_id}.txt")
                second_chunk_path = os.path.join(second_temp_dir, f"chunk_{bucket_id}.txt")
                
                # Skip if first file doesn't have this bucket
                if not os.path.exists(first_chunk_path):
                    continue
                
                # If second file doesn't have this bucket, all lines in first bucket are unique
                if not os.path.exists(second_chunk_path):
                    with open(first_chunk_path, 'r', encoding='utf-8') as first_chunk:
                        for line in first_chunk:
                            parts = line.strip().split('\t', 1)
                            if len(parts) > 1:
                                total_count += 1
                                unique_count += 1
                                out_file.write(f"{parts[1]}\n")
                    continue
                
                # Both files have this bucket, need to compare
                # Load the second chunk into a set (only the hashes)
                second_hashes = set()
                with open(second_chunk_path, 'r', encoding='utf-8') as second_chunk:
                    for line in second_chunk:
                        parts = line.strip().split('\t', 1)
                        if parts:
                            second_hashes.add(parts[0])
                
                # Compare with first chunk
                with open(first_chunk_path, 'r', encoding='utf-8') as first_chunk:
                    for line in first_chunk:
                        parts = line.strip().split('\t', 1)
                        if len(parts) > 1:
                            total_count += 1
                            if parts[0] not in second_hashes:
                                unique_count += 1
                                out_file.write(f"{parts[1]}\n")
        
        print(f"Comparison complete.")
        print(f"Total lines in first file: {total_count:,}")
        print(f"Unique lines found: {unique_count:,}")
        print(f"Results written to {output_file}")
        
    finally:
        # Clean up temporary directories
        print("Cleaning up temporary files...")
        shutil.rmtree(first_temp_dir)
        shutil.rmtree(second_temp_dir)

def main():
    parser = argparse.ArgumentParser(description='Find lines unique to the first file when compared to the second file.')
    parser.add_argument('--first-file', help='Path to the first file')
    parser.add_argument('--second-file', help='Path to the second file')
    parser.add_argument('--output-file', help='Path to the output file for unique lines (will be .txt)')
    parser.add_argument('--temp-dir', help='Directory to use for temporary files')
    parser.add_argument('--no-gui', action='store_true',
                        help='Run without GUI file selection (requires all file arguments)')
    args = parser.parse_args()
    
    # If no-gui is specified, require all file arguments
    if args.no_gui:
        if not all([args.first_file, args.second_file, args.output_file]):
            print("Error: All file paths must be provided when using --no-gui")
            return 1
        first_file = args.first_file
        second_file = args.second_file
        output_file = args.output_file if args.output_file.endswith('.txt') else args.output_file + '.txt'
        temp_dir = args.temp_dir
    else:
        # Use GUI file selection with manual input fallback
        first_file = args.first_file or browse_file("Select first file")
        if not first_file:
            print("Error: First file selection cancelled")
            return 1
            
        second_file = args.second_file or browse_file("Select second file")
        if not second_file:
            print("Error: Second file selection cancelled")
            return 1
            
        output_file = args.output_file or browse_save_file("Select output file location")
        if not output_file:
            print("Error: Output file selection cancelled")
            return 1
        if not output_file.endswith('.txt'):
            output_file += '.txt'
        
        temp_dir = args.temp_dir
        if not temp_dir:
            use_custom_temp = input("Do you want to specify a custom temporary directory? (y/n): ").lower().startswith('y')
            if use_custom_temp:
                print("Please specify a directory path for temporary files.")
                temp_dir = browse_directory("Select directory for temporary files")
                if not temp_dir:
                    print("No directory specified, using default system temporary directory")
    
    # Validate files exist (for input files only)
    for file_path in [first_file, second_file]:
        if not os.path.isfile(file_path):
            print(f"Error: File does not exist: {file_path}")
            return 1
    
    # Validate temp directory if specified
    if temp_dir and not os.path.isdir(temp_dir):
        try:
            os.makedirs(temp_dir)
            print(f"Created temporary directory: {temp_dir}")
        except Exception as e:
            print(f"Error creating temporary directory: {e}")
            return 1
    
    find_unique_lines_disk_based(first_file, second_file, output_file, temp_dir)
    return 0

if __name__ == "__main__":
    exit(main())