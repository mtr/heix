"""File path handling and format detection utilities."""

from pathlib import Path

# Supported output formats and their Pillow format names
SUPPORTED_FORMATS: dict[str, str] = {
    '.jpg': 'JPEG',
    '.jpeg': 'JPEG',
    '.png': 'PNG',
    '.webp': 'WEBP',
    '.tiff': 'TIFF',
    '.tif': 'TIFF',
    '.bmp': 'BMP',
    '.gif': 'GIF',
}

# Extensions that are considered HEIF input files
HEIF_EXTENSIONS: set[str] = {'.heic', '.heif', '.hif'}


def is_heif_file(path: Path) -> bool:
    """Check if a file has a HEIF extension."""
    return path.suffix.lower() in HEIF_EXTENSIONS


def get_format_from_extension(path: Path) -> str | None:
    """Get the Pillow format name from a file extension.

    Returns None if the extension is not supported.
    """
    return SUPPORTED_FORMATS.get(path.suffix.lower())


def get_extension_for_format(format_name: str) -> str:
    """Get the canonical file extension for a format name.

    Args:
        format_name: Format name like 'jpeg', 'png', etc. (case-insensitive)

    Returns:
        Extension including the dot, e.g., '.jpg'

    Raises:
        ValueError: If the format is not supported.
    """
    format_lower = format_name.lower()

    # Direct mapping for common format names
    format_to_extension: dict[str, str] = {
        'jpeg': '.jpg',
        'jpg': '.jpg',
        'png': '.png',
        'webp': '.webp',
        'tiff': '.tiff',
        'tif': '.tiff',
        'bmp': '.bmp',
        'gif': '.gif',
    }

    if format_lower in format_to_extension:
        return format_to_extension[format_lower]

    raise ValueError(
        f'Unsupported format: {format_name}. '
        f'Supported formats: {", ".join(sorted(set(format_to_extension.keys())))}',
    )


def generate_output_path(
    input_path: Path,
    output_format: str,
    output_dir: Path | None = None,
) -> Path:
    """Generate the output path for a converted file.

    Args:
        input_path: The input HEIF file path.
        output_format: The target format (e.g., 'jpeg', 'png').
        output_dir: Optional output directory. If None, uses input file's directory.

    Returns:
        The output path with the appropriate extension.
    """
    extension = get_extension_for_format(output_format)
    output_name = input_path.stem + extension

    if output_dir is not None:
        return output_dir / output_name
    return input_path.parent / output_name


def list_supported_formats() -> list[str]:
    """Return a sorted list of supported output format names."""
    return sorted(set(SUPPORTED_FORMATS.values()))
