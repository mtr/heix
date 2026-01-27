"""Core HEIF image conversion logic."""

from dataclasses import dataclass
from pathlib import Path

import pillow_heif
from PIL import Image, UnidentifiedImageError

from heix.utils import get_format_from_extension, is_heif_file

# Register HEIF opener with Pillow (idempotent)
pillow_heif.register_heif_opener()

# Default maximum image size in megapixels (width * height / 1_000_000)
DEFAULT_MAX_MEGAPIXELS = 100


@dataclass
class ConversionResult:
    """Result of a conversion operation."""

    input_path: Path
    output_path: Path
    success: bool
    error: str | None = None


@dataclass
class ConversionOptions:
    """Options for image conversion."""

    quality: int = 85
    preserve_exif: bool = True
    max_megapixels: int = DEFAULT_MAX_MEGAPIXELS


def _validate_output_path(
    output_path: Path, base_dir: Path | None = None
) -> str | None:
    """Validate that output path is safe (no path traversal).

    Args:
        output_path: The proposed output path.
        base_dir: Optional base directory to restrict writes to.

    Returns:
        Error message if validation fails, None if valid.
    """
    try:
        resolved = output_path.resolve()
    except (OSError, ValueError) as e:
        return f'Invalid output path: {e}'

    # Check for path traversal attempts in the path string
    path_str = str(output_path)
    if '..' in path_str:
        return f'Path traversal not allowed: {output_path}'

    # If base_dir specified, ensure output is within it
    if base_dir is not None:
        try:
            base_resolved = base_dir.resolve()
            if not str(resolved).startswith(str(base_resolved)):
                return f'Output path must be within {base_dir}: {output_path}'
        except (OSError, ValueError) as e:
            return f'Invalid base directory: {e}'

    return None


def _check_image_size(img: Image.Image, max_megapixels: int) -> str | None:
    """Check if image exceeds size limits.

    Returns:
        Error message if too large, None if within limits.
    """
    megapixels = (img.width * img.height) / 1_000_000
    if megapixels > max_megapixels:
        return (
            f'Image too large: {megapixels:.1f}MP exceeds limit of '
            f'{max_megapixels}MP ({img.width}x{img.height})'
        )
    return None


def convert_heif(
    input_path: Path,
    output_path: Path,
    options: ConversionOptions | None = None,
    base_dir: Path | None = None,
) -> ConversionResult:
    """Convert a HEIF image to another format.

    Args:
        input_path: Path to the input HEIF file.
        output_path: Path for the output file. Format is determined by extension.
        options: Conversion options (quality, EXIF preservation, size limits).
        base_dir: Optional base directory to restrict output writes to.

    Returns:
        ConversionResult indicating success or failure.
    """
    if options is None:
        options = ConversionOptions()

    # Validate input file
    if not input_path.exists():
        return ConversionResult(
            input_path=input_path,
            output_path=output_path,
            success=False,
            error=f'Input file does not exist: {input_path}',
        )

    if not is_heif_file(input_path):
        return ConversionResult(
            input_path=input_path,
            output_path=output_path,
            success=False,
            error=f'Not a HEIF file: {input_path}',
        )

    # Validate output path (security: prevent path traversal)
    path_error = _validate_output_path(output_path, base_dir)
    if path_error:
        return ConversionResult(
            input_path=input_path,
            output_path=output_path,
            success=False,
            error=path_error,
        )

    # Validate output format
    output_format = get_format_from_extension(output_path)
    if output_format is None:
        return ConversionResult(
            input_path=input_path,
            output_path=output_path,
            success=False,
            error=f'Unsupported output format: {output_path.suffix}',
        )

    try:
        with Image.open(input_path) as img:
            # Security: Check image size limits to prevent resource exhaustion
            size_error = _check_image_size(img, options.max_megapixels)
            if size_error:
                return ConversionResult(
                    input_path=input_path,
                    output_path=output_path,
                    success=False,
                    error=size_error,
                )

            # Extract EXIF data if available and preservation is requested
            exif_data = None
            if options.preserve_exif:
                exif_data = img.getexif()
                # Only keep if there's actual data
                if not exif_data:
                    exif_data = None

            # Ensure output directory exists
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # Prepare save arguments
            save_kwargs: dict = {}

            # Add quality for formats that support it
            if output_format in ('JPEG', 'WEBP'):
                save_kwargs['quality'] = options.quality

            # Add EXIF data if available and format supports it
            if exif_data is not None and output_format in (
                'JPEG',
                'PNG',
                'WEBP',
                'TIFF',
            ):
                save_kwargs['exif'] = exif_data

            # Handle RGBA -> RGB conversion for JPEG
            if output_format == 'JPEG' and img.mode in ('RGBA', 'P'):
                img = img.convert('RGB')

            # Save the image
            img.save(output_path, format=output_format, **save_kwargs)

        return ConversionResult(
            input_path=input_path,
            output_path=output_path,
            success=True,
        )

    except FileNotFoundError as e:
        return ConversionResult(
            input_path=input_path,
            output_path=output_path,
            success=False,
            error=f'File not found: {e}',
        )
    except UnidentifiedImageError as e:
        return ConversionResult(
            input_path=input_path,
            output_path=output_path,
            success=False,
            error=f'Invalid or corrupted image: {e}',
        )
    except PermissionError as e:
        return ConversionResult(
            input_path=input_path,
            output_path=output_path,
            success=False,
            error=f'Permission denied: {e}',
        )
    except OSError as e:
        return ConversionResult(
            input_path=input_path,
            output_path=output_path,
            success=False,
            error=f'I/O error: {e}',
        )


def get_image_info(path: Path) -> dict | None:
    """Get basic information about a HEIF image.

    Returns None if the file cannot be read.
    """
    try:
        with Image.open(path) as img:
            return {
                'width': img.width,
                'height': img.height,
                'mode': img.mode,
                'format': img.format,
                'has_exif': bool(img.getexif()),
            }
    except Exception:
        return None
