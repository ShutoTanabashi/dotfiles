#!/usr/bin/env python3
"""Check that package-sources.csv agrees with the package list files."""

from __future__ import annotations

import argparse
import csv
import sys
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from io import StringIO
from pathlib import Path
from types import MappingProxyType


class Os(StrEnum):
    MACOS = "macos"
    ARCH = "arch"
    UBUNTU = "ubuntu"
    WINDOWS = "windows"


class Manager(StrEnum):
    BREW = "brew"
    PACMAN = "pacman"
    AUR = "aur"
    APT = "apt"
    SNAP = "snap"
    SNAP_CLASSIC = "snap-classic"
    SCOOP = "scoop"
    WINGET = "winget"
    MSYS2 = "msys2"
    CARGO = "cargo"
    MISE = "mise"
    NPM = "npm"
    INSTALLER = "installer"


class Profile(StrEnum):
    SERVER_MINIMAL = "server-minimal"
    SERVER_FULL = "server-full"
    DESKTOP_MINIMAL = "desktop-minimal"
    DESKTOP_FULL = "desktop-full"
    WM_DESKTOP_FULL = "wm-desktop-full"


@dataclass(frozen=True)
class Entry:
    tool: str
    package: str
    os: Os | None
    manager: Manager
    path: Path
    line: int


@dataclass(frozen=True)
class PackageLists:
    entries: tuple[Entry, ...]

    @classmethod
    def from_files(cls, pkg_dir: Path) -> PackageLists:
        tool_by_package: dict[str, str] = {}
        for tool, aliases in PACKAGE_ALIASES.items():
            for package in (tool, *aliases):
                previous = tool_by_package.get(package)
                if previous is not None and previous != tool:
                    raise ValueError(
                        f"package alias {package!r} maps to both "
                        f"{previous!r} and {tool!r}"
                    )
                tool_by_package[package] = tool

        entries: list[Entry] = []
        profiles = {item.value for item in Profile}
        for path in sorted(pkg_dir.glob("*/*.txt")):
            relative = path.relative_to(pkg_dir)
            area = relative.parts[0]
            os_name = next((item for item in Os if item.value == area), None)
            if area == "common":
                os_name = None
            elif os_name is None:
                raise ValueError(f"{path}: unrecognized package list filename")

            manager: Manager | None = None
            stem = path.stem
            for candidate in sorted(
                Manager, key=lambda item: len(item.value), reverse=True
            ):
                if candidate is Manager.INSTALLER:
                    continue
                prefix = f"{candidate.value}-"
                if stem.startswith(prefix) and stem[len(prefix) :] in profiles:
                    manager = candidate
                    break
            if manager is None:
                raise ValueError(f"{path}: unrecognized package list filename")

            for line_number, line in enumerate(
                path.read_text(encoding="utf-8").splitlines(), 1
            ):
                package = line.strip()
                if package:
                    entries.append(
                        Entry(
                            tool_by_package.get(package, package),
                            package,
                            os_name,
                            manager,
                            path,
                            line_number,
                        )
                    )
        return cls(tuple(entries))


@dataclass(frozen=True)
class SourceRow:
    tool: str
    managers: Mapping[Os, Manager | None]

    def manager_for(self, os_name: Os) -> Manager | None:
        return self.managers[os_name]


@dataclass(frozen=True)
class SourceCatalog:
    path: Path
    rows: tuple[SourceRow, ...]

    @classmethod
    def from_file(cls, csv_path: Path) -> SourceCatalog:
        rows: list[SourceRow] = []
        expected_header = ["tool", *(os_name.value for os_name in Os)]
        text = csv_path.read_bytes().decode("utf-8")
        reader = csv.DictReader(StringIO(text, newline=""))
        if reader.fieldnames != expected_header:
            raise ValueError(f"{csv_path}: header must be {','.join(expected_header)}")
        for line_number, row in enumerate(reader, 2):
            if None in row:
                raise ValueError(f"{csv_path}:{line_number}: too many columns")
            if any(row.get(column) is None for column in expected_header):
                raise ValueError(f"{csv_path}:{line_number}: too few columns")
            tool = row["tool"]
            if not tool:
                raise ValueError(f"{csv_path}:{line_number}: empty tool name")
            if any(existing.tool == tool for existing in rows):
                raise ValueError(f"{csv_path}:{line_number}: duplicate tool {tool!r}")
            managers: dict[Os, Manager | None] = {}
            for os_name in Os:
                manager_name = row[os_name.value]
                manager = next(
                    (item for item in Manager if item.value == manager_name), None
                )
                if manager_name and manager is None:
                    raise ValueError(
                        f"{csv_path}:{line_number}: unknown manager "
                        f"{manager_name!r} in {os_name} column"
                    )
                managers[os_name] = manager
            rows.append(SourceRow(tool, MappingProxyType(managers)))
        return cls(csv_path, tuple(rows))

    def row_for(self, tool: str) -> SourceRow | None:
        return next((row for row in self.rows if row.tool == tool), None)


@dataclass(frozen=True)
class Installer:
    tool: str
    os: Os
    path: Path


@dataclass(frozen=True)
class InstallerIndex:
    scripts: tuple[Installer, ...]

    @classmethod
    def from_files(cls, pkg_dir: Path) -> InstallerIndex:
        scripts: list[Installer] = []
        seen: set[tuple[str, Os]] = set()
        paths = sorted(pkg_dir.glob("*/installers/*/*"))
        for path in paths:
            if not path.is_file():
                continue
            parts = path.relative_to(pkg_dir).parts
            layer = parts[2]
            if layer not in {item.value for item in Profile}:
                raise ValueError(f"{path}: unrecognized installer layer {layer!r}")
            tool = ""
            extension = ""
            for suffix, ext in (("-install.sh", "sh"), ("-install.ps1", "ps1")):
                if path.name.endswith(suffix):
                    tool = path.name[: -len(suffix)]
                    extension = ext
                    break
            os_name = next((item for item in Os if item.value == parts[0]), None)
            if not tool or os_name is None:
                raise ValueError(f"{path}: unrecognized installer script filename")
            expected = "ps1" if os_name is Os.WINDOWS else "sh"
            if extension != expected:
                raise ValueError(
                    f"{path}: installer script must use .{expected} for {os_name}"
                )
            if (tool, os_name) in seen:
                raise ValueError(
                    f"{path}: duplicate installer script for {tool}/{os_name}"
                )
            seen.add((tool, os_name))
            scripts.append(Installer(tool, os_name, path))
        return cls(tuple(scripts))

    def contains(self, tool: str, os_name: Os) -> bool:
        return any(
            script.tool == tool and script.os is os_name for script in self.scripts
        )


@dataclass(frozen=True)
class MiseTools:
    path: Path
    keys: frozenset[str]

    @classmethod
    def from_file(cls, path: Path) -> MiseTools:
        config = tomllib.loads(path.read_bytes().decode("utf-8"))
        tools = config.get("tools", {})
        if not isinstance(tools, dict):
            raise ValueError(f"{path}: [tools] must be a table")
        return cls(path, frozenset(tools))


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
    "mise": ("jdx.mise",),
    "neovim": ("nvim",),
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

# Map mise-managed tools in package-sources.csv to keys in the [tools]
# section of home/dot_config/mise/config.toml.
MISE_TOOL_KEYS = {
    "marp": "npm:@marp-team/marp-cli",
    "neovim-node-provider": "npm:neovim",
    "node": "node",
}


def check_package_lists_match_csv(
    package_lists: PackageLists, catalog: SourceCatalog
) -> None:
    """Assert that package-list-backed CSV entries and txt files agree."""
    package_list_keys: set[tuple[str, Os, Manager]] = set()
    for entry in package_lists.entries:
        row = catalog.row_for(entry.tool)
        if row is None:
            raise AssertionError(
                f"{entry.path}:{entry.line}: {entry.package!r} "
                f"has no CSV row for {entry.tool!r}"
            )
        targets = tuple(Os) if entry.os is None else (entry.os,)
        for os_name in targets:
            actual = row.manager_for(os_name)
            if actual is not entry.manager:
                actual_name = actual.value if actual is not None else "<blank>"
                raise AssertionError(
                    f"{entry.path}:{entry.line}: {entry.package!r} uses "
                    f"{entry.manager.value}, but CSV {entry.tool}/{os_name} "
                    f"is {actual_name!r}"
                )
            package_list_keys.add((entry.tool, os_name, entry.manager))

    for row in catalog.rows:
        for os_name in Os:
            manager = row.manager_for(os_name)
            if manager is None or manager in (Manager.MISE, Manager.INSTALLER):
                continue
            if (row.tool, os_name, manager) not in package_list_keys:
                raise AssertionError(
                    f"{catalog.path}: CSV entry {row.tool}/{os_name}={manager.value} "
                    "has no matching package list entry"
                )


def check_installers_match_csv(
    catalog: SourceCatalog, installers: InstallerIndex
) -> None:
    """Assert that CSV installer entries and pkg installer scripts agree."""
    for row in catalog.rows:
        for os_name in Os:
            if row.manager_for(os_name) is Manager.INSTALLER and not installers.contains(
                row.tool, os_name
            ):
                raise AssertionError(
                    f"{catalog.path}: installer entry {row.tool}/{os_name} "
                    "has no matching installer script"
                )

    for script in installers.scripts:
        row = catalog.row_for(script.tool)
        if row is None or row.manager_for(script.os) is not Manager.INSTALLER:
            raise AssertionError(
                f"{script.path}: installer script has no matching CSV entry "
                f"{script.tool}/{script.os}=installer"
            )


def check_mise_tools_match_csv(catalog: SourceCatalog, mise: MiseTools) -> None:
    """Assert CSV mise tools once per tool and check mapped config keys back."""
    for row in catalog.rows:
        if Manager.MISE not in row.managers.values():
            continue
        expected_key = MISE_TOOL_KEYS.get(row.tool)
        if expected_key is None:
            raise AssertionError(
                f"{catalog.path}: tool {row.tool!r} uses mise but has no key mapping"
            )
        if expected_key not in mise.keys:
            raise AssertionError(
                f"{catalog.path}: tool {row.tool!r} uses mise but {expected_key!r} "
                f"is absent from {mise.path}"
            )

    tool_by_mise_key = {key: tool for tool, key in MISE_TOOL_KEYS.items()}
    for key in sorted(mise.keys.intersection(tool_by_mise_key)):
        tool = tool_by_mise_key[key]
        row = catalog.row_for(tool)
        if row is None or Manager.MISE not in row.managers.values():
            raise AssertionError(
                f"{mise.path}: mise tool {key!r} for {tool!r} "
                "has no matching CSV mise entry"
            )


def check_csv_rows_have_install_source(catalog: SourceCatalog) -> None:
    """Assert that every CSV tool has a non-blank manager in at least one OS."""
    for row in catalog.rows:
        if all(manager is None for manager in row.managers.values()):
            raise AssertionError(
                f"{catalog.path}: tool {row.tool!r} has only blank OS columns"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pkg-dir",
        type=Path,
        default=Path(__file__).resolve().parent,
        help=argparse.SUPPRESS,
    )
    args = parser.parse_args()
    pkg_dir = args.pkg_dir.resolve()
    csv_path = pkg_dir / "package-sources.csv"
    mise_path = pkg_dir.parent / "home" / "dot_config" / "mise" / "config.toml"
    package_lists: PackageLists | None = None
    catalog: SourceCatalog | None = None
    try:
        package_lists = PackageLists.from_files(pkg_dir)
        catalog = SourceCatalog.from_file(csv_path)
        installers = InstallerIndex.from_files(pkg_dir)
        mise = MiseTools.from_file(mise_path)
        check_package_lists_match_csv(package_lists, catalog)
        check_installers_match_csv(catalog, installers)
        check_mise_tools_match_csv(catalog, mise)
        check_csv_rows_have_install_source(catalog)
    except (OSError, ValueError, AssertionError, csv.Error) as error:
        location = f"{mise_path}: " if isinstance(error, tomllib.TOMLDecodeError) else ""
        print(f"ERROR: {location}{error}", file=sys.stderr)
        entry_count = len(package_lists.entries) if package_lists else 0
        tool_count = len(catalog.rows) if catalog else 0
        print(
            f"FAILED: 1 error(s), {entry_count} package entries, "
            f"{tool_count} CSV tools",
            file=sys.stderr,
        )
        return 1
    print(f"OK: {len(catalog.rows)} tools, {len(package_lists.entries)} package entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
