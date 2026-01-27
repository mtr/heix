"""Core HEIF image conversion logic."""

from dataclasses import dataclass
from pathlib import Path

import pillow_heif
from PIL import Image

from heix.utils import get_format_from_extension, is_heif_file

# Register HEIF opener with Pillow
pillow_heif.register_heif_opener()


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


def convert_heif(
    input_path: Path,
    output_path: Path,
    options: ConversionOptions | None = None,
) -> ConversionResult:
    """Convert a HEIF image to another format.

    Args:
        input_path: Path to the input HEIF file.
        output_path: Path for the output file. Format is determined by extension.
        options: Conversion options (quality, EXIF preservation).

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

    except Exception as e:
        return ConversionResult(
            input_path=input_path,
            output_path=output_path,
            success=False,
            error=str(e),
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
