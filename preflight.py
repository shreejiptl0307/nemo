"""Cross-platform preflight checker and auto-installer for Nemo prerequisites."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field

from gui_injector import get_os


@dataclass
class PreflightResult:
    os_name: str
    python_ok: bool
    missing_tools: list[str] = field(default_factory=list)
    install_command: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.python_ok and not self.missing_tools


def _detect_linux_installer(packages: list[str]) -> list[str]:
    """Return the package manager install command for the current Linux distro."""
    prefix = ["sudo"] if os.geteuid() != 0 and shutil.which("sudo") else []
    if shutil.which("apt-get"):
        return [*prefix, "apt-get", "install", "-y", *packages]
    if shutil.which("dnf"):
        return [*prefix, "dnf", "install", "-y", *packages]
    if shutil.which("pacman"):
        return [*prefix, "pacman", "-S", "--noconfirm", *packages]
    if shutil.which("zypper"):
        return [*prefix, "zypper", "install", "-y", *packages]
    return []


def check_prerequisites() -> PreflightResult:
    """Check Python version and OS-specific GUI/clipboard tools."""
    os_name = get_os()
    python_ok = sys.version_info >= (3, 9)
    missing: list[str] = []
    install_cmd: list[str] = []
    notes: list[str] = []

    if not python_ok:
        notes.append(f"Python 3.9+ is required (found {sys.version.split()[0]}).")

    if os_name == "macos":
        for tool in ("osascript", "pbcopy", "pbpaste"):
            if not shutil.which(tool):
                missing.append(tool)
        notes.append(
            "macOS: Ensure your terminal app has Accessibility permission "
            "(System Settings -> Privacy & Security -> Accessibility)."
        )
    elif os_name == "windows":
        if not shutil.which("powershell"):
            missing.append("powershell")
    else:
        is_wayland = (
            os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"
            or bool(os.environ.get("WAYLAND_DISPLAY"))
        )
        if is_wayland:
            pkgs: list[str] = []
            if not shutil.which("wtype"):
                missing.append("wtype")
                pkgs.append("wtype")
            if not shutil.which("wl-copy"):
                missing.append("wl-copy")
                pkgs.append("wl-clipboard")
            if pkgs:
                install_cmd = _detect_linux_installer(pkgs)
        else:
            pkgs = []
            if not shutil.which("xdotool"):
                missing.append("xdotool")
                pkgs.append("xdotool")
            if not (shutil.which("xclip") or shutil.which("xsel")):
                missing.append("xclip")
                pkgs.append("xclip")
            if pkgs:
                install_cmd = _detect_linux_installer(pkgs)

    return PreflightResult(
        os_name=os_name,
        python_ok=python_ok,
        missing_tools=missing,
        install_command=install_cmd,
        notes=notes,
    )


def ensure_prerequisites(*, auto_yes: bool = False, interactive: bool = True) -> bool:
    """Check prerequisites and offer to install missing dependencies if possible."""
    result = check_prerequisites()

    for note in result.notes:
        print(f"[preflight] {note}")

    if not result.python_ok:
        print("[preflight] Please upgrade Python to 3.9 or newer.", file=sys.stderr)
        return False

    if not result.missing_tools:
        print(f"[preflight] All prerequisites satisfied for {result.os_name}.")
        return True

    print(f"[preflight] Missing required tools for {result.os_name}: {', '.join(result.missing_tools)}")
    if not result.install_command:
        print("[preflight] Please install them using your system package manager and re-run.", file=sys.stderr)
        return False

    cmd_str = " ".join(result.install_command)
    if not auto_yes:
        if not interactive:
            print(f"[preflight] Run to install: {cmd_str}")
            return False
        answer = input(f"Install missing tools now with `{cmd_str}`? [y/N]: ").strip().lower()
        if answer not in ("y", "yes"):
            return False

    print(f"[preflight] Running: {cmd_str}")
    if "apt-get" in result.install_command:
        prefix = ["sudo"] if result.install_command[0] == "sudo" else []
        subprocess.run([*prefix, "apt-get", "update"], check=False)
    proc = subprocess.run(result.install_command)
    return proc.returncode == 0 and check_prerequisites().ok


def main() -> None:
    parser = argparse.ArgumentParser(description="Check and install Nemo OS prerequisites.")
    parser.add_argument("--yes", "-y", action="store_true", help="Automatically install missing tools without prompting")
    parser.add_argument("--check-only", action="store_true", help="Only check prerequisites without prompting to install")
    args = parser.parse_args()

    ok = ensure_prerequisites(auto_yes=args.yes, interactive=not args.check_only)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
