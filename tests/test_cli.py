"""Tests for heix.cli module."""

from pathlib import Path

from typer.testing import CliRunner

from heix.cli import _parse_inputs_and_output, app

runner = CliRunner()


class TestHelpAndInfo:
    def test_help_flag(self):
        result = runner.invoke(app, ['--help'])
        assert result.exit_code == 0
        assert 'Convert HEIF/HEIC' in result.output

    def test_version_flag(self):
        result = runner.invoke(app, ['--version'])
        assert result.exit_code == 0
        assert 'heix' in result.output

    def test_list_formats_flag(self):
        result = runner.invoke(app, ['--list-formats'])
        assert result.exit_code == 0
        assert 'JPEG' in result.output
        assert 'PNG' in result.output
        assert 'WEBP' in result.output


class TestParseInputsAndOutput:
    def test_empty_paths(self):
        inputs, output = _parse_inputs_and_output([])
        assert inputs == []
        assert output is None

    def test_single_heic_file(self):
        inputs, output = _parse_inputs_and_output([Path('photo.heic')])
        assert inputs == [Path('photo.heic')]
        assert output is None

    def test_heic_with_jpg_output(self, tmp_path: Path):
        heic = tmp_path / 'photo.heic'
        heic.touch()
        jpg = tmp_path / 'output.jpg'
        # jpg doesn't exist, so it's treated as output
        inputs, output = _parse_inputs_and_output([heic, jpg])
        assert inputs == [heic]
        assert output == jpg

    def test_multiple_heic_files(self, tmp_path: Path):
        heic1 = tmp_path / 'photo1.heic'
        heic2 = tmp_path / 'photo2.heic'
        heic1.touch()
        heic2.touch()
        inputs, output = _parse_inputs_and_output([heic1, heic2])
        assert inputs == [heic1, heic2]
        assert output is None


class TestInputValidation:
    def test_no_args_shows_error(self):
        result = runner.invoke(app, [])
        # Typer shows "Missing argument" error when required argument is missing
        assert result.exit_code == 2

    def test_nonexistent_file(self, tmp_path: Path):
        result = runner.invoke(
            app,
            [str(tmp_path / 'nonexistent.heic'), '--format=jpg'],
        )
        assert result.exit_code == 1
        assert 'not found' in result.output.lower()

    def test_non_heif_file_rejected(self, tmp_path: Path):
        jpg_file = tmp_path / 'test.jpg'
        jpg_file.touch()

        result = runner.invoke(app, [str(jpg_file), '--format=png'])
        assert result.exit_code == 1
        assert 'no heif' in result.output.lower()


class TestBatchMode:
    def test_batch_mode_requires_format(self, tmp_path: Path):
        heic_file = tmp_path / 'test.heic'
        heic_file.touch()

        result = runner.invoke(app, [str(heic_file)])
        assert result.exit_code == 1
        assert 'requires --format' in result.output.lower()

    def test_dry_run_mode(self, tmp_path: Path):
        heic_file = tmp_path / 'test.heic'
        heic_file.touch()

        result = runner.invoke(
            app,
            [str(heic_file), '--format=jpg', '--dry-run'],
        )
        assert result.exit_code == 0
        assert 'would convert' in result.output.lower()

    def test_verbose_mode(self, tmp_path: Path):
        heic_file = tmp_path / 'test.heic'
        heic_file.touch()

        result = runner.invoke(
            app,
            [str(heic_file), '--format=jpg', '--dry-run', '--verbose'],
        )
        assert result.exit_code == 0
        assert 'would convert' in result.output.lower()

    def test_force_flag_accepted(self, tmp_path: Path):
        heic_file = tmp_path / 'test.heic'
        heic_file.touch()

        result = runner.invoke(
            app,
            [str(heic_file), '--format=jpg', '--dry-run', '--force'],
        )
        assert result.exit_code == 0


class TestSingleFileMode:
    def test_single_file_with_output_and_format_error(self, tmp_path: Path):
        heic_file = tmp_path / 'test.heic'
        heic_file.touch()
        output_file = tmp_path / 'output.jpg'

        result = runner.invoke(
            app,
            [str(heic_file), str(output_file), '--format=png'],
        )
        assert result.exit_code == 1
        assert 'cannot use --format' in result.output.lower()

    def test_single_file_with_output_and_output_dir_error(self, tmp_path: Path):
        heic_file = tmp_path / 'test.heic'
        heic_file.touch()
        output_file = tmp_path / 'output.jpg'
        output_dir = tmp_path / 'output'

        result = runner.invoke(
            app,
            [str(heic_file), str(output_file), f'--output-dir={output_dir}'],
        )
        assert result.exit_code == 1
        assert 'cannot use --output-dir' in result.output.lower()

    def test_unsupported_output_extension(self, tmp_path: Path):
        heic_file = tmp_path / 'test.heic'
        heic_file.touch()
        output_file = tmp_path / 'output.xyz'

        # xyz is not a supported format, so it's not detected as output
        # Instead, it's treated as another input, and the error is "no heif files"
        result = runner.invoke(app, [str(heic_file), str(output_file)])
        assert result.exit_code == 1
        # Either "not found" (if xyz doesn't exist) or "no heif" (if it exists but isn't heif)


class TestQualityOption:
    def test_quality_option_accepted(self, tmp_path: Path):
        heic_file = tmp_path / 'test.heic'
        heic_file.touch()

        result = runner.invoke(
            app,
            [str(heic_file), '--format=jpg', '--quality=95', '--dry-run'],
        )
        assert result.exit_code == 0

    def test_quality_min_value(self, tmp_path: Path):
        heic_file = tmp_path / 'test.heic'
        heic_file.touch()

        result = runner.invoke(
            app,
            [str(heic_file), '--format=jpg', '--quality=1', '--dry-run'],
        )
        assert result.exit_code == 0

    def test_quality_max_value(self, tmp_path: Path):
        heic_file = tmp_path / 'test.heic'
        heic_file.touch()

        result = runner.invoke(
            app,
            [str(heic_file), '--format=jpg', '--quality=100', '--dry-run'],
        )
        assert result.exit_code == 0


class TestParallelOption:
    def test_parallel_option_accepted(self, tmp_path: Path):
        heic_file = tmp_path / 'test.heic'
        heic_file.touch()

        result = runner.invoke(
            app,
            [str(heic_file), '--format=jpg', '--parallel=4', '--dry-run'],
        )
        assert result.exit_code == 0

    def test_parallel_short_option(self, tmp_path: Path):
        heic_file = tmp_path / 'test.heic'
        heic_file.touch()

        result = runner.invoke(
            app,
            [str(heic_file), '--format=jpg', '-j4', '--dry-run'],
        )
        assert result.exit_code == 0

    def test_parallel_auto_workers(self, tmp_path: Path):
        heic_file = tmp_path / 'test.heic'
        heic_file.touch()

        # -j0 means auto-detect worker count
        result = runner.invoke(
            app,
            [str(heic_file), '--format=jpg', '-j0', '--dry-run'],
        )
        assert result.exit_code == 0

    def test_parallel_sequential(self, tmp_path: Path):
        heic_file = tmp_path / 'test.heic'
        heic_file.touch()

        # -j1 means sequential (no parallel)
        result = runner.invoke(
            app,
            [str(heic_file), '--format=jpg', '-j1', '--dry-run'],
        )
        assert result.exit_code == 0
