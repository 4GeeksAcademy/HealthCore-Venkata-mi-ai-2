"""Start Flower only when basic auth is configured.

The monitor is an admin interface. It must not come up with the
unauthenticated API enabled, and the password is never written to stdout.
"""

from __future__ import annotations

import os
import sys


def parse_basic_auth(value: str) -> str:
    """Return ``user:password`` or raise ValueError when it is missing."""
    auth = value.strip()
    user, sep, password = auth.partition(":")
    if not sep or not user or not password:
        raise ValueError("FLOWER_BASIC_AUTH must be user:password")
    return auth


def main() -> None:
    try:
        auth = parse_basic_auth(os.environ.get("FLOWER_BASIC_AUTH", ""))
    except ValueError:
        sys.stderr.write("FLOWER_BASIC_AUTH must be set to user:password before Flower starts.\n")
        raise SystemExit(1) from None
    os.environ["FLOWER_UNAUTHENTICATED_API"] = "false"
    broker = os.environ.get("REDIS_URL", "redis://redis:6379/0").strip() or "redis://redis:6379/0"
    os.execvp(
        "celery",
        [
            "celery",
            "-A",
            "services.celery_app",
            f"--broker={broker}",
            "flower",
            "--port=5555",
            f"--basic_auth={auth}",
        ],
    )


if __name__ == "__main__":
    main()
