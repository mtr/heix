"""Tests for heix.converter module."""

from pathlib import Path

import pillow_heif
import pytest
from PIL import Image

from heix.converter import (
    DEFAULT_MAX_MEGAPIXELS,
    ConversionOptions,
    ConversionResult,
    _check_image_size,
    _validate_output_path,
    convert_heif,
)

# Register HEIF opener for tests
pillow_heif.register_heif_opener()


class TestConversionResult:
    def test_success_result(self):
        result = ConversionResult(
            input_path=Path('input.heic'),
            output_path=Path('output.jpg'),
            success=True,
        )
        assert result.success is True
        assert result.error is None

    def test_failure_result(self):
        result = ConversionResult(
            input_path=Path('input.heic'),
            output_path=Path('output.jpg'),
            success=False,
            error='File not found',
        )
        assert result.success is False
        assert result.error == 'File not found'


class TestConversionOptions:
    def test_default_values(self):
        options = ConversionOptions()
        assert options.quality == 85
        assert options.preserve_exif is True
        assert options.max_megapixels == DEFAULT_MAX_MEGAPIXELS

    def test_custom_values(self):
        options = ConversionOptions(quality=95, preserve_exif=False)
        assert options.quality == 95
        assert options.preserve_exif is False

    def test_custom_max_megapixels(self):
        options = ConversionOptions(max_megapixels=50)
        assert options.max_megapixels == 50


class TestConvertHeif:
    def test_input_file_not_exists(self, tmp_path: Path):
        input_path = tmp_path / 'nonexistent.heic'
        output_path = tmp_path / 'output.jpg'

        result = convert_heif(input_path, output_path)

        assert result.success is False
        assert 'does not exist' in result.error

    def test_not_a_heif_file(self, tmp_path: Path):
        input_path = tmp_path / 'image.jpg'
        input_path.touch()
        output_path = tmp_path / 'output.png'

        result = convert_heif(input_path, output_path)

        assert result.success is False
        assert 'Not a HEIF file' in result.error

    def test_unsupported_output_format(self, tmp_path: Path):
        input_path = tmp_path / 'image.heic'
        input_path.touch()
        output_path = tmp_path / 'output.xyz'

        result = convert_heif(input_path, output_path)

        assert result.success is False
        assert 'Unsupported output format' in result.error


class TestConvertHeifIntegration:
    """Integration tests using programmatically generated HEIF files."""

    @pytest.fixture
    def sample_heic(self, tmp_path: Path) -> Path:
        """Create a sample HEIC file for testing."""
        # Create a simple RGB image
        img = Image.new('RGB', (100, 100), color=(255, 128, 64))
        heic_path = tmp_path / 'sample.heic'
        img.save(heic_path, format='HEIF')
        return heic_path

    @pytest.fixture
    def sample_heic_with_alpha(self, tmp_path: Path) -> Path:
        """Create a sample HEIC file with alpha channel."""
        img = Image.new('RGBA', (100, 100), color=(255, 128, 64, 200))
        heic_path = tmp_path / 'sample_alpha.heic'
        img.save(heic_path, format='HEIF')
        return heic_path

    def test_convert_heic_to_jpeg(self, sample_heic: Path, tmp_path: Path):
        output_path = tmp_path / 'output.jpg'
        result = convert_heif(sample_heic, output_path)

        assert result.success is True
        assert output_path.exists()

        # Verify output is valid JPEG
        with Image.open(output_path) as img:
            assert img.format == 'JPEG'
            assert img.size == (100, 100)

    def test_convert_heic_to_png(self, sample_heic: Path, tmp_path: Path):
        output_path = tmp_path / 'output.png'
        result = convert_heif(sample_heic, output_path)

        assert result.success is True
        assert output_path.exists()

        with Image.open(output_path) as img:
            assert img.format == 'PNG'

    def test_convert_heic_to_webp(self, sample_heic: Path, tmp_path: Path):
        output_path = tmp_path / 'output.webp'
        result = convert_heif(sample_heic, output_path)

        assert result.success is True
        assert output_path.exists()

        with Image.open(output_path) as img:
            assert img.format == 'WEBP'

    def test_convert_heic_to_tiff(self, sample_heic: Path, tmp_path: Path):
        output_path = tmp_path / 'output.tiff'
        result = convert_heif(sample_heic, output_path)

        assert result.success is True
        assert output_path.exists()

        with Image.open(output_path) as img:
            assert img.format == 'TIFF'

    def test_convert_heic_to_bmp(self, sample_heic: Path, tmp_path: Path):
        output_path = tmp_path / 'output.bmp'
        result = convert_heif(sample_heic, output_path)

        assert result.success is True
        assert output_path.exists()

        with Image.open(output_path) as img:
            assert img.format == 'BMP'

    def test_convert_heic_to_gif(self, sample_heic: Path, tmp_path: Path):
        output_path = tmp_path / 'output.gif'
        result = convert_heif(sample_heic, output_path)

        assert result.success is True
        assert output_path.exists()

        with Image.open(output_path) as img:
            assert img.format == 'GIF'

    def test_rgba_to_jpeg_conversion(
        self, sample_heic_with_alpha: Path, tmp_path: Path
    ):
        """JPEG doesn't support alpha, so RGBA should convert to RGB."""
        output_path = tmp_path / 'output.jpg'
        result = convert_heif(sample_heic_with_alpha, output_path)

        assert result.success is True
        with Image.open(output_path) as img:
            assert img.mode == 'RGB'

    def test_quality_setting(self, sample_heic: Path, tmp_path: Path):
        """Test that quality setting affects output file size."""
        output_low = tmp_path / 'low_quality.jpg'
        output_high = tmp_path / 'high_quality.jpg'

        convert_heif(
            sample_heic, output_low, ConversionOptions(quality=10)
        )
        convert_heif(
            sample_heic, output_high, ConversionOptions(quality=100)
        )

        # Higher quality should produce larger file
        assert output_high.stat().st_size > output_low.stat().st_size

    def test_creates_output_directory(self, sample_heic: Path, tmp_path: Path):
        """Test that missing output directories are created."""
        output_path = tmp_path / 'nested' / 'dirs' / 'output.jpg'

        result = convert_heif(sample_heic, output_path)

        assert result.success is True
        assert output_path.exists()

    def test_corrupted_heif_file(self, tmp_path: Path):
        """Test handling of corrupted/invalid HEIF content."""
        input_path = tmp_path / 'corrupted.heic'
        input_path.write_bytes(b'not a valid heif file')
        output_path = tmp_path / 'output.jpg'

        result = convert_heif(input_path, output_path)

        assert result.success is False
        assert result.error is not None


class TestImageSizeLimit:
    """Tests for image size limit enforcement."""

    def test_check_image_size_within_limit(self):
        img = Image.new('RGB', (1000, 1000))  # 1 megapixel
        error = _check_image_size(img, max_megapixels=10)
        assert error is None

    def test_check_image_size_exceeds_limit(self):
        img = Image.new('RGB', (5000, 5000))  # 25 megapixels
        error = _check_image_size(img, max_megapixels=10)
        assert error is not None
        assert '25.0MP' in error
        assert '10MP' in error

    def test_convert_rejects_oversized_image(self, tmp_path: Path):
        """Test that conversion fails for images exceeding size limit."""
        # Create a larger HEIF image
        img = Image.new('RGB', (2000, 2000))  # 4 megapixels
        heic_path = tmp_path / 'large.heic'
        img.save(heic_path, format='HEIF')

        output_path = tmp_path / 'output.jpg'
        options = ConversionOptions(max_megapixels=1)  # 1MP limit

        result = convert_heif(heic_path, output_path, options)

        assert result.success is False
        assert 'too large' in result.error.lower()


class TestPathValidation:
    """Tests for path validation security features."""

    def test_valid_path(self, tmp_path: Path):
        output_path = tmp_path / 'output.jpg'
        error = _validate_output_path(output_path)
        assert error is None

    def test_path_with_traversal_rejected(self, tmp_path: Path):
        output_path = tmp_path / '..' / 'output.jpg'
        error = _validate_output_path(output_path)
        assert error is not None
        assert 'traversal' in error.lower()

    def test_path_within_base_dir(self, tmp_path: Path):
        base_dir = tmp_path / 'output'
        base_dir.mkdir()
        output_path = base_dir / 'image.jpg'
        error = _validate_output_path(output_path, base_dir)
        assert error is None

    def test_path_outside_base_dir_rejected(self, tmp_path: Path):
        base_dir = tmp_path / 'output'
        base_dir.mkdir()
        output_path = tmp_path / 'elsewhere' / 'image.jpg'
        error = _validate_output_path(output_path, base_dir)
        assert error is not None
        assert 'must be within' in error.lower()


class TestSecurityFeatures:
    """Tests for security-related features."""

    def test_path_traversal_in_output_rejected(self, tmp_path: Path):
        input_path = tmp_path / 'image.heic'
        input_path.touch()
        # Attempt to write outside tmp_path using path traversal
        output_path = tmp_path / '..' / 'escape.jpg'

        result = convert_heif(input_path, output_path)

        assert result.success is False
        assert result.error is not None
        assert 'traversal' in result.error.lower()

    def test_convert_heif_with_base_dir_restriction(self, tmp_path: Path):
        input_path = tmp_path / 'image.heic'
        input_path.touch()
        allowed_dir = tmp_path / 'allowed'
        allowed_dir.mkdir()
        output_path = tmp_path / 'not_allowed' / 'output.jpg'

        result = convert_heif(input_path, output_path, base_dir=allowed_dir)

        assert result.success is False
        assert result.error is not None
        assert 'must be within' in result.error.lower()
