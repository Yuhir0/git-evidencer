import argparse
import logging
import sys
from pathlib import Path
from dataclasses import asdict

from git_evidencer.core import (
    ConfigurationManager,
    Configuration,
    GitReportAdapter,
    ImageRenderer,
    get_month,
    get_project,
    generate_filename,
)


def parse_arguments() -> argparse.Namespace:
    """Defines and parses CLI arguments using subparsers for distinct commands."""
    parser = argparse.ArgumentParser(
        description="Git Evidencer: Generate PNG snapshots of git reports."
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Command: configure
    config_parser = subparsers.add_parser(
        "configure", help="Save default configuration"
    )
    config_parser.add_argument("-e", "--email", help="Author email")
    config_parser.add_argument("-a", "--author", help="Author name for filename")
    config_parser.add_argument("-o", "--output-dir", help="Directory to save the PNG")

    # Command: generate
    gen_parser = subparsers.add_parser(
        "generate", help="Generate the screenshot evidence"
    )
    gen_parser.add_argument(
        "-m", "--month", help="Target month (YYYY-MM). Defaults to current month."
    )
    gen_parser.add_argument("-e", "--email", help="Override author email temporarily")
    gen_parser.add_argument("-a", "--author", help="Override author name temporarily")
    gen_parser.add_argument(
        "-p", "--project", help="Project name (defaults to current directory)"
    )
    gen_parser.add_argument(
        "-o", "--output-dir", help="Override output directory temporarily"
    )

    # Command: report
    report_parser = subparsers.add_parser(
        "report", help="Output the git report to the terminal (no image)"
    )
    report_parser.add_argument(
        "-m", "--month", help="Target month (YYYY-MM). Defaults to current month."
    )
    report_parser.add_argument(
        "-e", "--email", help="Override author email temporarily"
    )

    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(1)

    return parser.parse_args()


def configuration_cmd(
    args: argparse.Namespace, config_manager: ConfigurationManager
) -> None:
    saved_config = config_manager.load()
    if args.email:
        saved_config.email = args.email
    if args.author:
        saved_config.author_name = args.author
    if args.output_dir:
        saved_config.output_dir = args.output_dir

    config_manager.save(saved_config)
    logging.info("Configuration successfully updated and saved.")
    sys.exit(0)


def report_cmd(args: argparse.Namespace, config_manager: ConfigurationManager) -> None:
    """Executes the git logic and prints directly to the terminal."""
    saved_config = config_manager.load()
    target_email = args.email or saved_config.email
    target_month = get_month(args.month)
    project_folder = Path.cwd().name  # Raw folder name for the terminal prompt

    if not target_email:
        logging.error(
            "Email is required. Run 'configure -e <email>' or pass '-e' parameter."
        )
        sys.exit(1)

    try:
        raw_output = GitReportAdapter.generate_report(
            target_month, target_email, project_folder
        )
        # Write directly to standard output exactly as the bash script did
        sys.stdout.write(raw_output)
    except Exception as e:
        logging.error(str(e))
        sys.exit(1)


def generate_cmd(
    args: argparse.Namespace, config_manager: ConfigurationManager
) -> None:
    saved_config = config_manager.load()
    active_config = Configuration(
        email=args.email or saved_config.email,
        author_name=args.author or saved_config.author_name,
        output_dir=args.output_dir or saved_config.output_dir or str(Path.cwd()),
    )

    # Dynamic deduction for optional parameters
    target_month = get_month(args.month)
    target_project = get_project(args.project)
    project_folder = Path.cwd().name

    # Validate state
    missing_fields = [k for k, v in asdict(active_config).items() if not v]
    if missing_fields:
        logging.error(
            f"Missing required configuration/arguments for: {', '.join(missing_fields)}"
        )
        logging.info("Tip: Run 'git-evidencer configure --help' to set defaults.")
        sys.exit(1)

    # Execution
    try:
        raw_output = GitReportAdapter.generate_report(
            target_month, active_config.email, project_folder
        )

        filename = generate_filename(
            target_month, active_config.author_name, target_project
        )
        output_path = Path(active_config.output_dir) / filename

        ImageRenderer.render(raw_output, output_path)
    except Exception as e:
        logging.error(str(e))
        sys.exit(1)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = parse_arguments()
    config_manager = ConfigurationManager()

    if args.command == "configure":
        configuration_cmd(args, config_manager)
    elif args.command == "report":
        report_cmd(args, config_manager)
    elif args.command == "generate":
        generate_cmd(args, config_manager)
