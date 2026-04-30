import sys
import re

def extract_coords(file_path):
    # Regex to find the number after 'x coordinate'
    pattern = re.compile(r"x coordinate\s+([-+]?\d*\.\d+|\d+)")

    try:
        # UTF-16 is the standard fix for the 0xff start byte error
        with open(file_path, 'r', encoding='utf-16') as f:
            for line in f:
                match = pattern.search(line)
                if match:
                    print(match.group(1))
    except UnicodeError:
        # Fallback if the file is actually a different UTF-16 variant
        with open(file_path, 'r', encoding='utf-16-le') as f:
            for line in f:
                match = pattern.search(line)
                if match:
                    print(match.group(1))
    except FileNotFoundError:
        print(f"Error: File '{file_path}' not found.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python extract.py <filename>")
    else:
        extract_coords(sys.argv[1])
