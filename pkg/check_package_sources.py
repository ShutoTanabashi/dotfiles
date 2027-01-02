#!/usr/bin/env python3
"""Check that package-sources.csv agrees with the package list files."""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

OSES = ("macos", "arch", "ubuntu", "windows")
MANAGERS = {
    "brew",
    "pacman",
    "aur",
    "apt",
    "snap",
    "snap-classic",
    "scoop",
    "winget",
    "msys2",
    "cargo",
    "mise",
    "npm",
    "installer",
}
PROFILES = {
    "server-minimal",
    "server-full",
    "desktop-minimal",
    "desktop-full",
    "wm-desktop-full",
}

# Map package-manager-specific names to one tool name in package-sources.csv.
# The canonical tool itself is accepted implicitly and does not need an entry.
PACKAGE_ALIASES = {
    "7zip": ("p7zip", "p7zip-full"),
    "alacritty": ("Alacritty.Alacritty",),
    "apm": ("microsoft/apm/apm", "apm-bin"),
    "clang": (
        "clangd",
        "mingw-w64-ucrt-x86_64-clang",
        "mingw-w64-ucrt-x86_64-clang-tools-extra",
    ),
    "chezmoi": ("twpayne.chezmoi",),
    "coretemp": ("ALCPU.CoreTemp",),
    "crystaldiskinfo": ("CrystalDewWorld.CrystalDiskInfo.ShizukuEdition",),
    "deepl": ("DeepL.DeepL",),
    "delta": ("git-delta",),
    "discord": ("Discord.Discord",),
    "fd": ("fd-find",),
    "firefox": ("Mozilla.Firefox.ja",),
    "gh": ("github-cli",),
    "git": ("Git.Git",),
    "go": ("golang",),
    "goneovim": ("goneovim-bin",),
    "google-chrome": ("Google.Chrome",),
    "google-drive": ("Google.GoogleDrive",),
    "herdr": ("herdr-bin",),
    "hwmonitor": ("CPUID.HWMonitor",),
    "imagemagick": ("ImageMagick.ImageMagick",),
    "kensington-works": ("Kensington.KensingtonWorks",),
    "lua": ("lua51", "lua5.1"),
    "marp": ("marp-cli",),
    "mise": ("jdx.mise",),
    "neovim": ("nvim",),
    "node": ("nodejs", "npm"),
    "notion": ("Notion.Notion",),
    "powershell": ("Microsoft.PowerShell",),
    "powertoys": ("Microsoft.PowerToys",),
    "rufus": ("Rufus.Rufus",),
    "rumdl": ("rvben.rumdl",),
    "steam": ("Valve.Steam",),
    "sumatrapdf": ("SumatraPDF.SumatraPDF",),
    "thunderbird": ("Mozilla.Thunderbird.ja",),
    "tree-sitter-cli": ("tree-sitter.tree-sitter-cli",),
    "vim": ("vim-common",),
    "visual-studio-build-tools": ("Microsoft.VisualStudio.2022.BuildTools",),
    "vivaldi": ("VivaldiTechnologies.Vivaldi",),
    "vlc": ("VideoLAN.VLC",),
    "vscode": ("visual-studio-code", "visual-studio-code-bin", "Microsoft.VisualStudioCode"),
    "wezterm": ("wez.wezterm",),
    "zathura": ("zathura-pdf-mupdf",),
    "zoom": ("Zoom.Zoom",),
}

# These tools are installed by commands in an OS README instead of a txt list.
DOCUMENTED_ONLY = {
    ("apm", "windows", "scoop"),
    ("gibo", "ubuntu", "installer"),
    ("herdr", "ubuntu", "installer"),
    ("herdr", "windows", "installer"),
    ("wezterm", "ubuntu", "installer"),
}
DOCUMENTED_ONLY.update(
    (tool, os_name, "mise")
    for tool in ("marp", "neovim-node-provider", "node")
    for os_name in OSES
)


@dataclass(frozen=True)
class Entry:
    tool: str
    package: str
    os: str | None
    manager: str
    path: Path
    line: int

    @property
    def location(self) -> str:
        return f"{self.path}:{self.line}"


def build_tool_by_package() -> tuple[dict[str, str], list[str]]:
    tool_by_package: dict[str, str] = {}
    errors: list[str] = []
    for tool, aliases in PACKAGE_ALIASES.items():
        for package in (tool, *aliases):
            previous = tool_by_package.get(package)
            if previous is not None and previous != tool:
                errors.append(
                    f"package alias {package!r} maps to both {previous!r} and {tool!r}"
                )
            tool_by_package[package] = tool
    return tool_by_package, errors


def parse_list_path(path: Path, pkg_dir: Path) -> tuple[str | None, str] | None:
    relative = path.relative_to(pkg_dir)
    area = relative.parts[0]
    if area == "common":
        os_name = None
    elif area in OSES:
        os_name = area
    else:
        return None

    stem = path.stem
    for manager in sorted(MANAGERS - {"installer"}, key=len, reverse=True):
        prefix = f"{manager}-"
        if stem.startswith(prefix) and stem[len(prefix) :] in PROFILES:
            return os_name, manager
    return None


def read_entries(pkg_dir: Path) -> tuple[list[Entry], list[str]]:
    tool_by_package, errors = build_tool_by_package()
    entries: list[Entry] = []
    for path in sorted(pkg_dir.glob("*/*.txt")):
        parsed = parse_list_path(path, pkg_dir)
        if parsed is None:
            errors.append(f"{path}: unrecognized package list filename")
            continue
        os_name, manager = parsed
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            package = line.strip()
            if not package:
                continue
            tool = tool_by_package.get(package, package)
            entries.append(
                Entry(tool, package, os_name, manager, path, line_number)
            )
    return entries, errors


def read_installers(
    pkg_dir: Path,
) -> tuple[dict[tuple[str, str, str], Path], list[str]]:
    installers: dict[tuple[str, str, str], Path] = {}
    errors: list[str] = []
    for path in sorted(pkg_dir.glob("*/installers/*/*")):
        if not path.is_file():
            continue
        parts = path.relative_to(pkg_dir).parts
        os_name = parts[0]
        layer = parts[2]
        if layer not in PROFILES:
            errors.append(f"{path}: unrecognized installer layer {layer!r}")
            continue
        tool = ""
        extension = ""
        for suffix, ext in (("-install.sh", "sh"), ("-install.ps1", "ps1")):
            if path.name.endswith(suffix):
                tool = path.name[: -len(suffix)]
                extension = ext
                break
        if not tool or os_name not in OSES:
            errors.append(f"{path}: unrecognized installer script filename")
            continue
        expected = "ps1" if os_name == "windows" else "sh"
        if extension != expected:
            errors.append(
                f"{path}: installer script must use .{expected} for {os_name}"
            )
            continue
        key = (tool, os_name, "installer")
        if key in installers:
            errors.append(f"{path}: duplicate installer script for {tool}/{os_name}")
            continue
        installers[key] = path
    return installers, errors


def read_sources(csv_path: Path) -> tuple[dict[str, dict[str, str]], list[str]]:
    errors: list[str] = []
    rows: dict[str, dict[str, str]] = {}
    expected_header = ["tool", *OSES]
    try:
        handle = csv_path.open(encoding="utf-8", newline="")
    except OSError as error:
        return {}, [f"{csv_path}: {error}"]
    with handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != expected_header:
            errors.append(
                f"{csv_path}: header must be {','.join(expected_header)}"
            )
            return rows, errors
        for line_number, row in enumerate(reader, 2):
            if None in row:
                errors.append(f"{csv_path}:{line_number}: too many columns")
                continue
            if any(row.get(column) is None for column in expected_header):
                errors.append(f"{csv_path}:{line_number}: too few columns")
                continue
            tool = row["tool"]
            if not tool:
                errors.append(f"{csv_path}:{line_number}: empty tool name")
                continue
            if tool in rows:
                errors.append(f"{csv_path}:{line_number}: duplicate tool {tool!r}")
                continue
            rows[tool] = row
            for os_name in OSES:
                manager = row[os_name]
                if manager and manager not in MANAGERS:
                    errors.append(
                        f"{csv_path}:{line_number}: unknown manager {manager!r} "
                        f"in {os_name} column"
                    )
    return rows, errors


def check(pkg_dir: Path) -> tuple[list[str], int, int]:
    csv_path = pkg_dir / "package-sources.csv"
    entries, entry_errors = read_entries(pkg_dir)
    rows, row_errors = read_sources(csv_path)
    installers, installer_errors = read_installers(pkg_dir)
    errors = [*entry_errors, *row_errors, *installer_errors]
    if entry_errors or row_errors or installer_errors:
        return errors, len(entries), len(rows)

    by_tool_os_manager: dict[tuple[str, str, str], list[Entry]] = defaultdict(list)
    referenced_tools = set()
    for entry in entries:
        row = rows.get(entry.tool)
        if row is None:
            errors.append(
                f"{entry.location}: {entry.package!r} has no CSV row for {entry.tool!r}"
            )
            continue
        referenced_tools.add(entry.tool)
        targets = OSES if entry.os is None else (entry.os,)
        for os_name in targets:
            actual = row[os_name]
            if actual != entry.manager:
                errors.append(
                    f"{entry.location}: {entry.package!r} uses {entry.manager}, "
                    f"but CSV {entry.tool}/{os_name} is {actual or '<blank>'!r}"
                )
                continue
            by_tool_os_manager[(entry.tool, os_name, entry.manager)].append(entry)

    for tool, row in rows.items():
        for os_name in OSES:
            manager = row[os_name]
            if not manager:
                continue
            key = (tool, os_name, manager)
            if key in DOCUMENTED_ONLY:
                referenced_tools.add(tool)
                continue
            if manager == "installer":
                if key not in installers:
                    errors.append(
                        f"{csv_path}: installer entry {tool}/{os_name} "
                        "has no matching installer script"
                    )
                else:
                    referenced_tools.add(tool)
                continue
            if key not in by_tool_os_manager:
                errors.append(
                    f"{csv_path}: CSV entry {tool}/{os_name}={manager} "
                    "has no matching package list entry"
                )

    for (tool, os_name, _manager), path in installers.items():
        row = rows.get(tool)
        if row is None or row[os_name] != "installer":
            errors.append(
                f"{path}: installer script has no matching CSV entry "
                f"{tool}/{os_name}=installer"
            )

    for tool in rows.keys() - referenced_tools:
        errors.append(f"{csv_path}: tool {tool!r} has no package or documented install")

    return errors, len(entries), len(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pkg-dir",
        type=Path,
        default=Path(__file__).resolve().parent,
        help=argparse.SUPPRESS,
    )
    args = parser.parse_args()
    errors, entry_count, tool_count = check(args.pkg_dir.resolve())
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(
            f"FAILED: {len(errors)} error(s), {entry_count} package entries, "
            f"{tool_count} CSV tools",
            file=sys.stderr,
        )
        return 1
    print(f"OK: {tool_count} tools, {entry_count} package entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
