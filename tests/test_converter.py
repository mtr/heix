"""Tests for heix.converter module."""

from pathlib import Path

import pytest

from heix.converter import ConversionOptions, ConversionResult, convert_heif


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

    def test_custom_values(self):
        options = ConversionOptions(quality=95, preserve_exif=False)
        assert options.quality == 95
        assert options.preserve_exif is False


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
    """Integration tests that require actual HEIF files.

    These tests are skipped if no test HEIF file is available.
    """

    @pytest.fixture
    def sample_heic_path(self) -> Path | None:
        """Return path to a sample HEIC file if available."""
        # Look for test images in common locations
        test_locations = [
            Path(__file__).parent / 'fixtures' / 'sample.heic',
            Path.home() / 'Downloads' / 'Photos' / 'sample.heic',
        ]
        for path in test_locations:
            if path.exists():
                return path
        return None

    @pytest.mark.skipif(
        not (Path(__file__).parent / 'fixtures' / 'sample.heic').exists(),
        reason='No sample HEIC file available',
    )
    def test_convert_heic_to_jpeg(self, sample_heic_path: Path, tmp_path: Path):
        if sample_heic_path is None:
            pytest.skip('No sample HEIC file available')

        output_path = tmp_path / 'output.jpg'
        result = convert_heif(sample_heic_path, output_path)

        assert result.success is True
        assert output_path.exists()
