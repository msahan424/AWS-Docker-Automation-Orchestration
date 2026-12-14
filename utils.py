from __future__ import annotations

import shutil
from typing import Optional, Sequence, Tuple


def safe_decode(data) -> str:
    """
    Safely decode output for printing/logging.

    Docker SDK (and some subprocess/HTTP calls) may return bytes.
    This helper ensures we can always print something readable by:
    - decoding bytes with UTF-8 (replace invalid chars)
    - falling back to str() for non-bytes data
    """
    if isinstance(data, (bytes, bytearray)):
        return data.decode("utf-8", errors="replace")
    return str(data)


def which(cmd: str) -> Optional[str]:
    """
    Return the full path to an executable if it exists in PATH.

    Used to check whether tools like 'docker' or 'docker-compose' are installed.
    """
    return shutil.which(cmd)


def get_compose_cmd() -> Optional[Sequence[str]]:
    """
    Detect the best Docker Compose command available on the system.

    Preference order:
    1) Docker Compose v2 plugin: `docker compose ...`
    2) Legacy Docker Compose v1 binary: `docker-compose ...`

    Returns:
        A command prefix suitable for subprocess calls, e.g.:
            ["docker", "compose"]  or  ["docker-compose"]
        Or None if Compose isn't available.

    Why we do this:
    - Different systems have different Compose installations.
    - This avoids hardcoding a single command and improves portability.
    """
    # First try: Docker + Compose v2 plugin
    if which("docker"):
        import subprocess
        try:
            # 'docker compose version' returns 0 if the plugin is available.
            r = subprocess.run(
                ["docker", "compose", "version"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            if r.returncode == 0:
                return ["docker", "compose"]
        except Exception:
            # Any unexpected error -> fall back to checking docker-compose.
            pass

    # Second try: legacy docker-compose v1 binary
    if which("docker-compose"):
        return ["docker-compose"]

    # Compose not found
    return None


def pick_from_list(items, prompt: str = "Choose #: ") -> Optional[int]:
    """
    Ask the user to select an item from a list.

    The user enters a number from 1..n.
    We return the selected index as 0-based (Python-friendly).

    Returns:
        - int (0-based index) if valid
        - None if the list is empty or input is invalid
    """
    if not items:
        return None

    raw = input(prompt).strip()
    try:
        idx = int(raw)
        if 1 <= idx <= len(items):
            return idx - 1
    except ValueError:
        # Non-numeric input => invalid choice
        pass

    return None


def short_tag(tags) -> str:
    """
    Return a short printable tag for Docker image tags.

    Docker images can have multiple tags; we display the first for readability.
    """
    return tags[0] if tags else "<none>"


def http_get(url: str, timeout_sec: int = 5) -> Tuple[int, str]:
    """
    Minimal HTTP GET helper used as "proof of communication" in the compose scenario.

    We keep this lightweight (standard library only), so the project doesn't
    depend on extra HTTP libraries.

    Args:
        url: URL to request (e.g. http://127.0.0.1:8080)
        timeout_sec: network timeout in seconds

    Returns:
        (status_code, body_preview)
        - status_code is the HTTP status (e.g. 200)
        - body_preview is first ~400 bytes of the response (decoded safely)
        If request fails, returns (-1, error_message).
    """
    try:
        import urllib.request

        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            body = resp.read(400)  # We only need a short preview for proof/logging
            return resp.getcode(), safe_decode(body)
    except Exception as e:
        # Use -1 to indicate an error (no HTTP status available)
        return -1, str(e)

