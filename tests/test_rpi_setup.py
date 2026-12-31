"""Tests for the interactive configuration of scripts/rpi-setup.sh."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "rpi-setup.sh"

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("openssl") is None,
    reason="bash and openssl are required",
)


def _run_wizard(*, api_key: str = "", monitor_api_key: str = "") -> tuple[str, str]:
    """Run only the wizard's prompts and return (API_KEY, MONITOR_API_KEY)."""
    source = SCRIPT.read_text(encoding="utf-8")
    start = source.index("prompt_value() {")
    end = source.index('info "Konfiguration erfasst.', start)
    answers = [
        api_key,
        "",  # SETTINGS_PASSWORD
        "",  # ORS_API_KEY
        "mail.example.com",
        "",  # IMAP_PORT
        "user",
        "secret",
        "",  # IMAP_FOLDER
        monitor_api_key,
    ]
    result = subprocess.run(
        [
            "bash",
            "-c",
            "set -euo pipefail\nwarn() { :; }\n"
            + source[start:end]
            + '\nprintf "RESULT %s %s\\n" "$API_KEY" "$MONITOR_API_KEY"\n',
        ],
        input="\n".join(answers) + "\n",
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    _, key, monitor_key = result.stdout.splitlines()[-1].split(" ")
    return key, monitor_key


def test_mail_api_key_defaults_to_generated_dashboard_key() -> None:
    key, monitor_key = _run_wizard()

    assert len(key) == 64
    assert monitor_key == key


def test_mail_api_key_defaults_to_entered_dashboard_key() -> None:
    assert _run_wizard(api_key="own-key") == ("own-key", "own-key")


def test_mail_api_key_can_be_overridden() -> None:
    assert _run_wizard(api_key="own-key", monitor_api_key="other") == ("own-key", "other")
