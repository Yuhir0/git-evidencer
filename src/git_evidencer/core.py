import calendar
import json
import logging
import re
import subprocess
import sys
from dataclasses import (
    asdict,
    dataclass,
)
from datetime import date
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

# ==============================================================================
# --- USER CONFIGURATION (CONSTANTS) ---
# ==============================================================================

APP_NAME = "git-evidencer"

BG_COLOR = "#0C0C0C"
TEXT_COLOR = "#CCCCCC"
FONT_SIZE = 14
FONT_FALLBACKS = ["DejaVuSansMono.ttf", "Courier New.ttf"]
PADDING_X = 20
PADDING_Y = 20
LINE_SPACING = 4
MIN_IMAGE_WIDTH = 600

TAB_SIZE = 4
MAX_LINES = 45
KEEP_TOP_LINES = 25
KEEP_BOTTOM_LINES = 15
TRUNCATION_MSG = "\x1b[36m:...skipping...\x1b[0m"

ANSI_COLORS = {
    "0": "#CCCCCC",
    "30": "#000000",
    "31": "#F14C4C",
    "32": "#23D18B",
    "33": "#F5F543",
    "34": "#569CD6",
    "35": "#D670D6",
    "36": "#29B8DB",
    "37": "#E5E5E5",
}

ANSI_REGEX = re.compile(r"(\x1b\[[0-9;]*m)")
ANSI_STRIP_REGEX = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")

# ==============================================================================
# --- DOMAIN MODELS ---
# ==============================================================================


@dataclass
class Configuration:
    """Represents the mutable state/configuration of the tool."""

    email: str = ""
    author_name: str = ""
    output_dir: str = ""


# ==============================================================================
# --- INFRASTRUCTURE / ADAPTERS ---
# ==============================================================================


class ConfigurationManager:
    """Handles loading and saving configuration following XDG Base Directory standards."""

    def __init__(self) -> None:
        self.config_dir = Path.home() / ".local" / "config" / APP_NAME
        self.config_file = self.config_dir / "config.json"

    def load(self) -> Configuration:
        """Loads configuration from disk or returns default if not found."""
        if not self.config_file.exists():
            return Configuration()

        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return Configuration(
                    **{k: v for k, v in data.items() if hasattr(Configuration, k)}
                )
        except (json.JSONDecodeError, OSError) as e:
            logging.warning(f"Failed to read config, using defaults. Error: {e}")
            return Configuration()

    def save(self, config: Configuration) -> None:
        """Serializes and saves the configuration to the XDG config directory."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(asdict(config), f, indent=4)


class GitReportAdapter:
    """Interacts with the local Git repository and mimics the legacy bash script."""

    @staticmethod
    def get_month_date_range(month_str: str) -> tuple[str, str]:
        """Calculates the exact start and end dates for a given YYYY-MM."""
        year, month = map(int, month_str.split("-"))
        last_day = calendar.monthrange(year, month)[1]
        return f"{month_str}-01", f"{month_str}-{last_day:02d}"

    @staticmethod
    def generate_report(month: str, email: str, project_folder: str) -> str:
        """Executes the git log command and prefixes it with a stylized terminal prompt."""
        start_date, end_date = GitReportAdapter.get_month_date_range(month)

        bold_blue = "\033[1;34m"
        reset = "\033[0m"

        header = (
            f"{bold_blue}{project_folder}{reset}$ git log \\\n"
            f'  --author="{email}" \\\n'
            f'  --since="{start_date}" \\\n'
            f'  --until="{end_date}" \\\n'
            f'  --pretty=format:"%h | %ad | %an | %s" \\\n'
            f"  --date=short \\\n"
            f"  --name-status\n"
        )

        git_cmd = [
            "git",
            "log",
            f"--author={email}",
            f"--since={start_date}",
            f"--until={end_date}",
            "--pretty=format:%h | %ad | %an | %s",
            "--date=short",
            "--name-status",
        ]

        try:
            result = subprocess.run(git_cmd, capture_output=True, text=True, check=True)
            return header + result.stdout
        except subprocess.CalledProcessError as e:
            logging.error(f"Git command failed with exit code {e.returncode}")
            logging.error(f"Stderr: {e.stderr}")
            raise RuntimeError(
                "Failed to generate git report. Are you inside a git repository?"
            ) from e


# ==============================================================================
# --- IMAGE RENDERING ENGINE ---
# ==============================================================================


class ImageRenderer:
    """Renders standard output text containing ANSI codes into a PNG image."""

    @staticmethod
    def _strip_ansi_codes(text: str) -> str:
        return ANSI_STRIP_REGEX.sub("", text)

    @staticmethod
    def _parse_ansi_color(code: str, current_color: str) -> str:
        match = re.match(r"\x1b\[([0-9;]*)m", code)
        if not match:
            return current_color

        parts = match.group(1).split(";")
        for part in parts:
            if part == "0" or part == "":
                current_color = TEXT_COLOR
            elif part in ANSI_COLORS:
                current_color = ANSI_COLORS[part]
        return current_color

    @staticmethod
    def _get_font() -> Any:
        for font_name in FONT_FALLBACKS:
            try:
                return ImageFont.truetype(font_name, FONT_SIZE)
            except OSError:
                continue
        return ImageFont.load_default(size=FONT_SIZE)

    @classmethod
    def _process_text(cls, raw_text: str) -> list[str]:
        text = raw_text.expandtabs(TAB_SIZE)
        lines = text.split("\n")

        if len(lines) > MAX_LINES:
            lines = (
                lines[:KEEP_TOP_LINES] + [TRUNCATION_MSG] + lines[-KEEP_BOTTOM_LINES:]
            )

        return lines

    @classmethod
    def _calculate_canvas_size(
        cls, lines: list[str], font: Any
    ) -> tuple[int, int, float]:
        dummy_img = Image.new("RGB", (1, 1))
        dummy_draw = ImageDraw.Draw(dummy_img)

        bbox = dummy_draw.textbbox((0, 0), "Ay", font=font)
        line_height = bbox[3] - bbox[1]

        max_width = 0.0
        for line in lines:
            clean_line = cls._strip_ansi_codes(line)
            if clean_line:
                line_width = dummy_draw.textlength(clean_line, font=font)
                max_width = max(max_width, line_width)

        image_width = int(max_width) + (PADDING_X * 2)
        image_width = max(image_width, MIN_IMAGE_WIDTH)
        image_height = (len(lines) * (line_height + LINE_SPACING)) + (PADDING_Y * 2)

        return int(image_width), int(image_height), float(line_height)

    @classmethod
    def _draw_canvas(
        cls, img: Image.Image, lines: list[str], font: Any, line_height: float
    ) -> None:
        draw = ImageDraw.Draw(img)
        current_y = float(PADDING_Y)

        for line in lines:
            parts = ANSI_REGEX.split(line)
            current_x = float(PADDING_X)
            current_color = TEXT_COLOR

            for part in parts:
                if not part:
                    continue

                if part.startswith("\x1b["):
                    current_color = cls._parse_ansi_color(part, current_color)
                    continue

                draw.text((current_x, current_y), part, font=font, fill=current_color)
                current_x += draw.textlength(part, font=font)

            current_y += line_height + LINE_SPACING

    @classmethod
    def render(cls, raw_text: str, output_path: Path) -> None:
        font = cls._get_font()
        lines = cls._process_text(raw_text)

        img_width, img_height, line_height = cls._calculate_canvas_size(lines, font)

        img = Image.new("RGB", (img_width, img_height), color=BG_COLOR)
        cls._draw_canvas(img, lines, font, line_height)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(output_path, format="PNG")
        logging.info(f"Success: Evidence saved to {output_path.resolve()}")


# ==============================================================================
# --- UTILS ---
# ==============================================================================


def generate_filename(month: str, author: str, project: str) -> str:
    """Formats the filename according to business rules: YYYYMM_Author_Project.png"""
    formatted_month = month.replace("-", "")
    return f"{formatted_month}_{author}_{project}.png"


def format_to_pascal_case(text: str) -> str:
    """Converts a string with hyphens, underscores, or spaces into PascalCase."""
    words = re.split(r"[-_\s]+", text)
    return "".join(word.capitalize() for word in words if word)


def get_month(month: str) -> str:
    if month and not re.match(r"^\d{4}-\d{2}$", month):
        logging.error("Invalid month format. Must be YYYY-MM.")
        sys.exit(1)
    return month or date.today().strftime("%Y-%m")


def get_project(project: str | None) -> str:
    return project or format_to_pascal_case(Path.cwd().name)
