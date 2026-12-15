"""job-scout: personal job-search assistant."""

__version__ = "0.1.0"


def main() -> None:
    """CLI entry point (`uv run job-scout ...`)."""
    from job_scout.cli import main as cli_main

    cli_main()
