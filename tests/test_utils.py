"""Tests for heix.utils module."""

from pathlib import Path

import pytest

from heix.utils import (
    generate_output_path,
    get_extension_for_format,
    get_format_from_extension,
    is_heif_file,
    list_supported_formats,
)


class TestIsHeifFile:
    def test_heic_extension(self):
        assert is_heif_file(Path('image.heic')) is True

    def test_heif_extension(self):
        assert is_heif_file(Path('image.heif')) is True

    def test_hif_extension(self):
        assert is_heif_file(Path('image.hif')) is True

    def test_uppercase_extension(self):
        assert is_heif_file(Path('image.HEIC')) is True

    def test_jpg_extension(self):
        assert is_heif_file(Path('image.jpg')) is False

    def test_png_extension(self):
        assert is_heif_file(Path('image.png')) is False


class TestGetFormatFromExtension:
    def test_jpg_extension(self):
        assert get_format_from_extension(Path('image.jpg')) == 'JPEG'

    def test_jpeg_extension(self):
        assert get_format_from_extension(Path('image.jpeg')) == 'JPEG'

    def test_png_extension(self):
        assert get_format_from_extension(Path('image.png')) == 'PNG'

    def test_webp_extension(self):
        assert get_format_from_extension(Path('image.webp')) == 'WEBP'

    def test_uppercase_extension(self):
        assert get_format_from_extension(Path('image.PNG')) == 'PNG'

    def test_unsupported_extension(self):
        assert get_format_from_extension(Path('image.heic')) is None

    def test_unknown_extension(self):
        assert get_format_from_extension(Path('image.xyz')) is None


class TestGetExtensionForFormat:
    def test_jpeg_format(self):
        assert get_extension_for_format('jpeg') == '.jpg'

    def test_jpg_format(self):
        assert get_extension_for_format('jpg') == '.jpg'

    def test_png_format(self):
        assert get_extension_for_format('png') == '.png'

    def test_uppercase_format(self):
        assert get_extension_for_format('JPEG') == '.jpg'

    def test_unsupported_format(self):
        with pytest.raises(ValueError, match='Unsupported format'):
            get_extension_for_format('heic')


class TestGenerateOutputPath:
    def test_same_directory(self):
        result = generate_output_path(Path('/photos/image.heic'), 'jpeg')
        assert result == Path('/photos/image.jpg')

    def test_with_output_dir(self):
        result = generate_output_path(
            Path('/photos/image.heic'),
            'png',
            output_dir=Path('/output'),
        )
        assert result == Path('/output/image.png')

    def test_preserves_stem(self):
        result = generate_output_path(
            Path('/photos/my-vacation-photo.heic'),
            'webp',
        )
        assert result == Path('/photos/my-vacation-photo.webp')


class TestListSupportedFormats:
    def test_returns_list(self):
        formats = list_supported_formats()
        assert isinstance(formats, list)

    def test_contains_common_formats(self):
        formats = list_supported_formats()
        assert 'JPEG' in formats
        assert 'PNG' in formats
        assert 'WEBP' in formats

    def test_is_sorted(self):
        formats = list_supported_formats()
        assert formats == sorted(formats)
