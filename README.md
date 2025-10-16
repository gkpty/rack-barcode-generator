# Rack Barcode Generator

A Python tool for generating barcode labels for rack storage systems. This tool reads rack data from a CSV file and generates printable labels with Code128 barcodes, organized by aisle and column.

## Features

- Generate Code128 barcodes for rack labels
- Support for both JPG and PDF output formats
- Automatic grouping by aisle and column
- Customizable label dimensions and DPI
- Support for custom fonts
- Cross-platform compatibility (Windows, macOS, Linux)

## Getting Started

### Prerequisites

- Python 3.7 or higher
- pip (Python package installer)

### Installation

1. **Clone or download this repository**
   ```bash
   git clone <repository-url>
   cd rack-barcode-generator
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv env
   ```

3. **Activate the virtual environment**
   
   On macOS/Linux:
   ```bash
   . env/bin/activate
   ```
   
   On Windows:
   ```bash
   env\Scripts\activate
   ```

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Basic Usage

```bash
python script.py racks.csv --out output --dpi 300
```

### Command Line Options

- `csv_path` (required): Path to the CSV file containing rack data
- `--out`: Output directory (default: "out_labels")
- `--dpi`: DPI for output images (default: 300)
- `--width-cm`: Label width in centimeters (default: 10.0)
- `--page-height-cm`: Page height in centimeters (default: 35.6)
- `--font`: Path to custom TTF font file
- `--format`: Output format - "jpg" or "pdf" (default: "jpg")

### Examples

Generate JPG labels with default settings:
```bash
python script.py racks.csv
```

Generate PDF labels with custom dimensions:
```bash
python script.py racks.csv --format pdf --width-cm 12.0 --page-height-cm 40.0
```

Generate high-resolution labels with custom font:
```bash
python script.py racks.csv --dpi 600 --font /path/to/font.ttf --out high_res_labels
```

## CSV Format

The CSV file should contain rack data with the following format:

```csv
name,barcode
A-C1-R5,WHAC1R5
A-C1-R4,WHAC1R4
B-C2-R1,WHBC2R1
```

### CSV Requirements

- **name**: Rack identifier (e.g., "A-C1-R5" for Aisle A, Column 1, Row 5)
- **barcode**: Barcode text to be encoded
- Headers are optional - if no headers are present, the first column is treated as name and second as barcode
- The tool automatically groups labels by aisle and column (e.g., "A-C1" groups all A-C1-* labels)

## Output

The tool generates one file per aisle-column group:

- **JPG format**: `A-C1.jpg`, `A-C2.jpg`, etc.
- **PDF format**: `A-C1.pdf`, `A-C2.pdf`, etc.

Each output file contains all the rack labels for that group, arranged vertically with:
- Rack name at the top
- Code128 barcode in the middle
- Barcode text at the bottom
- Thin black border around each label

## File Structure

```
rack-barcode-generator/
├── script.py              # Main script
├── requirements.txt       # Python dependencies
├── racks.csv             # Example CSV file
├── output/               # Generated labels (JPG format)
├── examples/             # Sample images and results
└── README.md            # This file
```

## Dependencies

- **Pillow**: Image processing and manipulation
- **python-barcode**: Code128 barcode generation

## Troubleshooting

### Font Issues
If you encounter font-related warnings, the script will fall back to system fonts. For best results, specify a custom font using the `--font` option.

### PDF Generation
PDF output requires the `reportlab` package. If not installed, the tool will fall back to JPG format.

### Permission Errors
Make sure the output directory is writable and you have permission to create files in the specified location.

## License

This project is open source. Please check the license file for details.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.
