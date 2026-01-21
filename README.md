# Large File Unique Lines (Disk-Based Comparator)

A Python utility to find lines that are **present in File 1 but NOT present in File 2**, designed for **very large text files** with minimal memory usage.

Instead of loading entire files into RAM, this tool uses a **disk-based chunking strategy**:
- Hashes each line (MD5)
- Buckets lines by hash prefix (`00`–`ff`)
- Sorts chunk files
- Compares buckets efficiently

Includes:
- CLI mode for automation
- Optional GUI file selection (Tkinter)
- Progress visualization using `tqdm`

---

## Features
- Disk-based processing for huge `.txt` files
- Low memory usage approach
- Hash bucketing + sorted chunk comparison
- Optional GUI file picker (Tkinter)
- Supports custom temporary directory selection
- Output is saved to a `.txt` file

---

## Tech Stack
- Python 3
- tqdm (progress bar)
- Tkinter (optional GUI file selection)
- hashlib / tempfile / shutil (disk-based processing)

---

## Installation

```bash
pip install -r requirements.txt
Usage
GUI Mode (default)
bash
Copy code
python unique_lines.py
The tool will prompt you to select:

First file

Second file

Output location

CLI Mode (No GUI)
bash
Copy code
python unique_lines.py --no-gui --first-file file1.txt --second-file file2.txt --output-file unique_output.txt
Optional: Use Custom Temp Directory
bash
Copy code
python unique_lines.py --no-gui \
  --first-file file1.txt \
  --second-file file2.txt \
  --output-file unique_output.txt \
  --temp-dir D:/temp_chunks
Output
The tool generates an output file containing only the lines unique to the first file:

unique_output.txt

Notes
Input files are treated as text line-by-line

Encoding errors are handled using errors="replace"

Best suited for large datasets where RAM-based comparison is not feasible

Disclaimer
This tool is intended for data processing and file comparison use cases only.