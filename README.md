# heix

A fast, simple CLI tool for converting HEIF/HEIC images to common formats.

## Features

- Convert Apple's HEIF/HEIC images to JPEG, PNG, WebP, TIFF, BMP, or GIF
- Single-file and batch conversion modes
- Parallel batch processing for faster conversions
- Preserves EXIF metadata by default
- Configurable output quality for JPEG/WebP
- Dry-run mode to preview operations
- Smart argument parsing—no need to memorize complex flag combinations

## Installation

### Using uv (recommended)

```bash
git clone https://github.com/yourusername/heix.git
cd heix
uv sync
```

### Using pip

```bash
git clone https://github.com/yourusername/heix.git
cd heix
pip install .
```

### System-wide access

After installation, create a symlink to run `heix` from anywhere:

```bash
ln -s "$(pwd)/bin/heix" ~/bin/heix
```

## Usage

### Single file conversion

```bash
# Convert to JPEG (format inferred from extension)
heix photo.heic photo.jpg

# Convert with explicit format
heix photo.heic --format=png
```

### Batch conversion

```bash
# Convert all HEIC files to JPEG in the same directory
heix *.heic --format=jpg

# Convert to a specific output directory
heix *.heic --format=png --output-dir=./converted

# Preview what would happen without converting
heix *.heic --format=jpg --dry-run

# Parallel conversion with 4 workers (requires --force)
heix *.heic --format=jpg --force --parallel=4

# Auto-detect optimal worker count
heix *.heic --format=jpg -F -j0
```

### Quality control

```bash
# Set JPEG/WebP quality (1-100, default: 85)
heix photo.heic photo.jpg --quality=95

# Strip EXIF metadata
heix photo.heic photo.jpg --no-exif
```

## CLI Reference

```
heix [OPTIONS] PATHS...
```

### Arguments

| Argument | Description |
|----------|-------------|
| `PATHS` | Input HEIF file(s), optionally followed by output file path |

### Options

| Option | Short | Description |
|--------|-------|-------------|
| `--format` | `-f` | Output format (jpeg, png, webp, tiff, bmp, gif) |
| `--output-dir` | `-o` | Output directory for batch conversions |
| `--quality` | `-q` | Output quality for JPEG/WebP (1-100, default: 85) |
| `--force` | `-F` | Overwrite existing files without confirmation |
| `--dry-run` | `-n` | Show what would be done without converting |
| `--verbose` | `-v` | Enable verbose output |
| `--no-exif` | | Do not preserve EXIF metadata |
| `--max-megapixels` | `-M` | Maximum image size in megapixels (default: 100) |
| `--parallel` | `-j` | Number of parallel workers (0=auto, 1=sequential) |
| `--list-formats` | `-l` | List supported output formats and exit |
| `--version` | `-V` | Show version and exit |
| `--help` | | Show help message |

## Supported Formats

| Input | Output |
|-------|--------|
| .heic, .heif, .hif | .jpg, .jpeg, .png, .webp, .tiff, .tif, .bmp, .gif |

## Development

### Setup

```bash
git clone https://github.com/yourusername/heix.git
cd heix
uv sync --all-extras
```

### Commands

```bash
# Run tests
uv run pytest tests/ -v

# Run specific test
uv run pytest tests/test_cli.py::TestHelpAndInfo -v

# Lint
uv run ruff check heix/ tests/

# Format
uv run ruff format heix/ tests/
```

### Project structure

```
heix/
├── converter.py   # Core image conversion logic
├── cli.py         # Typer-based CLI application
└── utils.py       # Format detection and path utilities
tests/
├── test_converter.py
├── test_cli.py
└── test_utils.py
```

## License

MIT
