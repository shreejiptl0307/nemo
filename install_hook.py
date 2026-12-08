"""Install or uninstall the Nemo Stop hook in Antigravity's hooks.json (global or per-workspace)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

DEFAULT_HOOKS_PATH = Path.home() / ".gemini" / "config" / "hooks.json"
HOOK_KEY = "nemo-telegram"
HOOK_SCRIPT = Path(__file__).resolve().parent / "hook_notify.py"


def resolve_hooks_path(hooks_path: Path | None = None, workspace: Path | None = None) -> Path:
    if hooks_path is not None:
        return hooks_path
    if workspace is not None:
        return workspace.resolve() / ".agents" / "hooks.json"
    return DEFAULT_HOOKS_PATH


def install_hook(
    hooks_path: Path = DEFAULT_HOOKS_PATH,
    python_bin: str = sys.executable,
    env_file: Path | None = None,
) -> Path:
    """Merge the nemo-telegram Stop hook into hooks.json without clobbering existing hooks."""
    hooks_path.parent.mkdir(parents=True, exist_ok=True)
    data: dict = {}
    if hooks_path.is_file():
        content = hooks_path.read_text(encoding="utf-8").strip()
        if content:
            data = json.loads(content)

    cmd = f'"{python_bin}" "{HOOK_SCRIPT}"'
    if env_file is not None:
        cmd += f' --env "{env_file.resolve()}"'
    # On Windows, cmd /c strips outer quotes when multiple quoted args exist unless wrapped.
    if os.name == "nt":
        cmd = f'"{cmd}"'

    data[HOOK_KEY] = {
        "Stop": [
            {
                "type": "command",
                "command": cmd,
                "timeout": 25,
            }
        ]
    }
    hooks_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return hooks_path


def uninstall_hook(hooks_path: Path = DEFAULT_HOOKS_PATH) -> bool:
    """Remove the nemo-telegram hook from hooks.json if present."""
    if not hooks_path.is_file():
        return False
    data = json.loads(hooks_path.read_text(encoding="utf-8") or "{}")
    if HOOK_KEY not in data:
        return False
    del data[HOOK_KEY]
    hooks_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage Nemo Stop hook in Antigravity hooks.json")
    parser.add_argument("--hooks-path", type=Path, default=None, help="Explicit path to hooks.json")
    parser.add_argument("--workspace", type=Path, default=None, help="Install into <workspace>/.agents/hooks.json")
    parser.add_argument("--env", type=Path, default=None, help="Path to .env file for this workspace's bot")
    parser.add_argument("--uninstall", action="store_true", help="Remove the Nemo Stop hook")
    args = parser.parse_args()

    target_hooks = resolve_hooks_path(args.hooks_path, args.workspace)

    if args.uninstall:
        removed = uninstall_hook(target_hooks)
        print(f"Removed '{HOOK_KEY}' from {target_hooks}" if removed else "Hook was not installed.")
    else:
        path = install_hook(target_hooks, env_file=args.env)
        print(f"Installed '{HOOK_KEY}' Stop hook in {path}")


if __name__ == "__main__":
    main()
