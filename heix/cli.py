"""Typer CLI application for heix."""

import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Annotated

import typer

from heix.converter import (
    DEFAULT_MAX_MEGAPIXELS,
    ConversionOptions,
    ConversionResult,
    convert_heif,
)
from heix.utils import (
    generate_output_path,
    get_extension_for_format,
    get_format_from_extension,
    is_heif_file,
    list_supported_formats,
)

app = typer.Typer(
    name='heix',
    help='Convert HEIF/HEIC images to other formats.',
    add_completion=False,
)


def _get_default_workers() -> int:
    """Get default number of parallel workers."""
    cpu_count = os.cpu_count() or 1
    return min(4, cpu_count)


def _print_verbose(message: str, verbose: bool) -> None:
    """Print a message if verbose mode is enabled."""
    if verbose:
        typer.echo(message)


def _confirm_overwrite(path: Path, force: bool) -> bool:
    """Ask for confirmation before overwriting a file.

    Returns True if we should proceed with the write.
    """
    if not path.exists():
        return True
    if force:
        return True
    return typer.confirm(f"Output file '{path}' exists. Overwrite?")


def _process_single_file(
    input_path: Path,
    output_path: Path,
    options: ConversionOptions,
    force: bool,
    dry_run: bool,
    verbose: bool,
) -> bool:
    """Process a single file conversion.

    Returns True if successful (or would be successful in dry-run mode).
    """
    # Check if we should overwrite
    if not _confirm_overwrite(output_path, force):
        _print_verbose(f'Skipped: {input_path} (output exists)', verbose)
        return False

    if dry_run:
        typer.echo(f'Would convert: {input_path} -> {output_path}')
        return True

    _print_verbose(f'Converting: {input_path} -> {output_path}', verbose)

    result: ConversionResult = convert_heif(input_path, output_path, options)

    if result.success:
        _print_verbose(f'Success: {output_path}', verbose)
        return True
    typer.secho(f'Error: {result.error}', fg=typer.colors.RED, err=True)
    return False


def version_callback(value: bool) -> None:
    """Print version and exit."""
    if value:
        from heix import __version__

        typer.echo(f'heix {__version__}')
        raise typer.Exit()


def list_formats_callback(value: bool) -> None:
    """List supported formats and exit."""
    if value:
        typer.echo('Supported output formats:')
        for fmt in list_supported_formats():
            typer.echo(f'  - {fmt}')
        raise typer.Exit()


def _convert_file_for_parallel(
    input_path: Path,
    output_path: Path,
    options: ConversionOptions,
) -> tuple[Path, ConversionResult]:
    """Convert a single file and return the result with input path.

    Used for parallel processing where we need to track which file each result
    belongs to.
    """
    result = convert_heif(input_path, output_path, options)
    return input_path, result


def _parse_inputs_and_output(
    paths: list[Path],
) -> tuple[list[Path], Path | None]:
    """Parse paths to separate inputs from optional output.

    If the last path has a supported output extension (not HEIF), it's treated as output.
    Otherwise, all paths are treated as inputs.

    Returns:
        Tuple of (input_paths, output_path or None)
    """
    if len(paths) == 0:
        return [], None

    if len(paths) == 1:
        # Single path - always an input
        return paths, None

    # Multiple paths - check if last one looks like an output
    last_path = paths[-1]

    # If last path has a supported output extension and doesn't exist as a file,
    # or exists but is not a HEIF file, treat it as output
    if get_format_from_extension(last_path) is not None and (
        not last_path.exists() or not is_heif_file(last_path)
    ):
        return paths[:-1], last_path

    # All paths are inputs
    return paths, None


@app.command()
def main(
    paths: Annotated[
        list[Path],
        typer.Argument(
            help='Input HEIF file(s), optionally followed by output file path.',
        ),
    ],
    format: Annotated[
        str | None,
        typer.Option(
            '--format',
            '-f',
            help='Output format (e.g., jpeg, png, webp).',
        ),
    ] = None,
    output_dir: Annotated[
        Path | None,
        typer.Option(
            '--output-dir',
            '-o',
            help='Output directory for converted files (batch mode).',
            file_okay=False,
            resolve_path=True,
        ),
    ] = None,
    quality: Annotated[
        int,
        typer.Option(
            '--quality',
            '-q',
            help='Output quality for JPEG/WEBP (1-100).',
            min=1,
            max=100,
        ),
    ] = 85,
    force: Annotated[
        bool,
        typer.Option(
            '--force',
            '-F',
            help='Overwrite existing files without asking.',
        ),
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option(
            '--dry-run',
            '-n',
            help='Show what would be done without actually converting.',
        ),
    ] = False,
    verbose: Annotated[
        bool,
        typer.Option(
            '--verbose',
            '-v',
            help='Enable verbose output.',
        ),
    ] = False,
    no_exif: Annotated[
        bool,
        typer.Option(
            '--no-exif',
            help='Do not preserve EXIF metadata.',
        ),
    ] = False,
    max_megapixels: Annotated[
        int,
        typer.Option(
            '--max-megapixels',
            '-M',
            help='Maximum image size in megapixels (width*height/1M).',
            min=1,
        ),
    ] = DEFAULT_MAX_MEGAPIXELS,
    parallel: Annotated[
        int,
        typer.Option(
            '--parallel',
            '-j',
            help='Number of parallel workers for batch conversion (0=auto, 1=sequential).',
            min=0,
        ),
    ] = 0,
    list_formats: Annotated[
        bool,
        typer.Option(
            '--list-formats',
            '-l',
            help='List supported output formats and exit.',
            callback=list_formats_callback,
            is_eager=True,
        ),
    ] = False,
    version: Annotated[
        bool,
        typer.Option(
            '--version',
            '-V',
            help='Show version and exit.',
            callback=version_callback,
            is_eager=True,
        ),
    ] = False,
) -> None:
    """Convert HEIF/HEIC images to other formats.

    Examples:

        heix input.heic output.jpg          # Single file, format from extension

        heix input.heic --format=png        # Single file, explicit format

        heix *.heic --format=jpg            # Batch convert to JPEG

        heix *.heic -f png -o ./converted   # Batch convert to directory

        heix *.heic -f jpg -j4              # Parallel batch with 4 workers

        heix *.heic -f jpg -j0              # Auto-detect worker count
    """
    # Parse inputs and optional output from positional arguments
    inputs, output = _parse_inputs_and_output(paths)

    # Validate that we have inputs
    if not inputs:
        typer.secho(
            'Error: No input files specified.',
            fg=typer.colors.RED,
            err=True,
        )
        typer.echo('Use --help for usage information.', err=True)
        raise typer.Exit(1)

    # Validate that input files exist
    missing_files = [p for p in inputs if not p.exists()]
    if missing_files:
        for f in missing_files:
            typer.secho(
                f'Error: File not found: {f}',
                fg=typer.colors.RED,
                err=True,
            )
        raise typer.Exit(1)

    # Filter to only HEIF files
    heif_files = [p for p in inputs if is_heif_file(p)]

    if not heif_files:
        typer.secho(
            'Error: No HEIF files found in input.',
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(1)

    # Validate argument combinations
    is_single_file_mode = len(heif_files) == 1 and output is not None
    is_batch_mode = len(heif_files) > 1 or (
        len(heif_files) == 1 and output is None
    )

    if is_single_file_mode:
        # Single file with explicit output
        if output_dir is not None:
            typer.secho(
                'Error: Cannot use --output-dir with explicit output path.',
                fg=typer.colors.RED,
                err=True,
            )
            raise typer.Exit(1)

        if format is not None:
            typer.secho(
                'Error: Cannot use --format with explicit output path '
                '(format is inferred from extension).',
                fg=typer.colors.RED,
                err=True,
            )
            raise typer.Exit(1)

        # Validate output format (output is guaranteed non-None in single file mode)
        if output is None or get_format_from_extension(output) is None:
            suffix = output.suffix if output else 'unknown'
            typer.secho(
                f'Error: Unsupported output format: {suffix}. '
                f'Supported: {", ".join(list_supported_formats())}',
                fg=typer.colors.RED,
                err=True,
            )
            raise typer.Exit(1)

    elif is_batch_mode:
        # Batch mode requires format
        if format is None:
            typer.secho(
                'Error: Batch mode requires --format option.',
                fg=typer.colors.RED,
                err=True,
            )
            raise typer.Exit(1)

        # Validate format
        try:
            get_extension_for_format(format)
        except ValueError as e:
            typer.secho(f'Error: {e}', fg=typer.colors.RED, err=True)
            raise typer.Exit(1) from None

    # Validate output_dir doesn't contain path traversal
    if output_dir is not None and '..' in str(output_dir):
        typer.secho(
            'Error: Path traversal (..) not allowed in output directory.',
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(1)

    # Prepare conversion options
    options = ConversionOptions(
        quality=quality,
        preserve_exif=not no_exif,
        max_megapixels=max_megapixels,
    )

    # Create output directory if specified
    if output_dir is not None and not dry_run:
        output_dir.mkdir(parents=True, exist_ok=True)

    # Build list of (input, output) pairs
    file_pairs: list[tuple[Path, Path]] = []
    for input_path in heif_files:
        if is_single_file_mode:
            out_path = output
        else:
            # format is guaranteed non-None in batch mode (validated above)
            if format is None:
                typer.secho(
                    'Error: Internal error - format is None in batch mode.',
                    fg=typer.colors.RED,
                    err=True,
                )
                raise typer.Exit(1)
            out_path = generate_output_path(input_path, format, output_dir)

        # out_path is guaranteed non-None at this point
        if out_path is None:
            typer.secho(
                f'Error: Failed to determine output path for {input_path}.',
                fg=typer.colors.RED,
                err=True,
            )
            raise typer.Exit(1)

        file_pairs.append((input_path, out_path))

    # Determine number of workers for parallel processing
    num_workers = parallel if parallel > 0 else _get_default_workers()
    use_parallel = is_batch_mode and num_workers > 1 and not dry_run and force

    # Process files
    success_count = 0
    error_count = 0

    if use_parallel:
        # Parallel processing for batch mode
        _print_verbose(
            f'Processing {len(file_pairs)} files with {num_workers} workers...',
            verbose,
        )

        with ThreadPoolExecutor(max_workers=num_workers) as executor:
            # Submit all conversion tasks
            futures = {
                executor.submit(
                    _convert_file_for_parallel, input_path, out_path, options
                ): input_path
                for input_path, out_path in file_pairs
            }

            # Process results as they complete
            for future in as_completed(futures):
                input_path = futures[future]
                try:
                    _, result = future.result()
                    if result.success:
                        _print_verbose(
                            f'Success: {result.output_path}', verbose
                        )
                        success_count += 1
                    else:
                        typer.secho(
                            f'Error ({input_path}): {result.error}',
                            fg=typer.colors.RED,
                            err=True,
                        )
                        error_count += 1
                except Exception as e:
                    typer.secho(
                        f'Error ({input_path}): {e}',
                        fg=typer.colors.RED,
                        err=True,
                    )
                    error_count += 1
    else:
        # Sequential processing (single file, dry-run, or no --force)
        for input_path, out_path in file_pairs:
            if _process_single_file(
                input_path,
                out_path,
                options,
                force,
                dry_run,
                verbose,
            ):
                success_count += 1
            else:
                error_count += 1

    # Summary for batch operations
    if len(heif_files) > 1:
        if dry_run:
            typer.echo(
                f'\nDry run: {success_count} file(s) would be converted.',
            )
        else:
            _print_verbose(
                f'\nConverted: {success_count}, Errors: {error_count}',
                verbose,
            )

    if error_count > 0:
        raise typer.Exit(1)


if __name__ == '__main__':
    app()
