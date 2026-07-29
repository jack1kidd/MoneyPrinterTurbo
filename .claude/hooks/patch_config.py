#!/usr/bin/env python3
"""Patch config.toml from environment variables at session start.

Only ever touches values that are still at their config.example.toml
default (empty string / empty list) so hand-edits made earlier in the
session are never clobbered. Never writes a secret into this file --
values are read from the environment each run and applied in place to
the gitignored config.toml.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config.toml"
EXAMPLE_PATH = ROOT / "config.example.toml"

# (section, key, env var) -> quoted string value, e.g. api_key = "..."
STRING_PATCHES = [
    ("elevenlabs", "api_key", "ELEVENLABS_API_KEY"),
    ("siliconflow", "api_key", "SILICONFLOW_API_KEY"),
    ("azure", "speech_key", "AZURE_TTS_SPEECH_KEY"),
    ("azure", "speech_region", "AZURE_TTS_SPEECH_REGION"),
    ("app", "gemini_api_key", "GEMINI_API_KEY"),
    ("app", "mimo_api_key", "MIMO_API_KEY"),
]

# (section, key, env var) -> single-element list value, e.g. pexels_api_keys = ["..."]
LIST_PATCHES = [
    ("app", "pexels_api_keys", "PEXELS_API_KEY"),
    ("app", "pixabay_api_keys", "PIXABAY_API_KEY"),
    ("app", "coverr_api_keys", "COVERR_API_KEY"),
]

# (section, key) -> literal replacement value, applied unconditionally while
# the file still holds the example default. These are recommended settings
# for this sandboxed environment (Edge TTS's free voice needs a websocket
# connection this proxy blocks; whisper subtitles work fully offline and
# don't depend on which TTS provider produced the audio).
DEFAULT_OVERRIDES = [
    ("app", "subtitle_provider", '"edge"', '"whisper"'),
    ("whisper", "model_size", '"large-v3"', '"large-v3-turbo"'),
]

SECTION_RE = re.compile(r"^\[(\w+)\]\s*$")


def main() -> int:
    if not CONFIG_PATH.is_file():
        if not EXAMPLE_PATH.is_file():
            print(f"patch_config: missing {EXAMPLE_PATH}, skipping", file=sys.stderr)
            return 0
        CONFIG_PATH.write_text(EXAMPLE_PATH.read_text())
        print(f"patch_config: created {CONFIG_PATH} from config.example.toml")

    lines = CONFIG_PATH.read_text().splitlines(keepends=True)
    section = None
    changed = False

    for i, line in enumerate(lines):
        m = SECTION_RE.match(line.strip())
        if m:
            section = m.group(1)
            continue
        if section is None:
            continue

        stripped = line.strip()

        for target_section, key, env_var in STRING_PATCHES:
            if section != target_section:
                continue
            if not re.match(rf'^{re.escape(key)}\s*=\s*""\s*$', stripped):
                continue
            value = os.environ.get(env_var, "").strip()
            if not value:
                continue
            lines[i] = f'{key} = "{value}"\n'
            changed = True
            print(f"patch_config: set [{section}].{key} from ${env_var}")

        for target_section, key, env_var in LIST_PATCHES:
            if section != target_section:
                continue
            if not re.match(rf"^{re.escape(key)}\s*=\s*\[\]\s*$", stripped):
                continue
            value = os.environ.get(env_var, "").strip()
            if not value:
                continue
            lines[i] = f'{key} = ["{value}"]\n'
            changed = True
            print(f"patch_config: set [{section}].{key} from ${env_var}")

        for target_section, key, old_value, new_value in DEFAULT_OVERRIDES:
            if section != target_section:
                continue
            if not re.match(rf"^{re.escape(key)}\s*=\s*{re.escape(old_value)}\s*$", stripped):
                continue
            lines[i] = f"{key} = {new_value}\n"
            changed = True
            print(f"patch_config: set [{section}].{key} = {new_value} (recommended default)")

    if changed:
        CONFIG_PATH.write_text("".join(lines))
    else:
        print("patch_config: no changes needed")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
