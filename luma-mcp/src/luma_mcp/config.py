"""Environment-driven configuration for the Luma MCP server."""

import os
from dataclasses import dataclass, field


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class Config:
    """Runtime configuration, read from environment variables.

    LUMA_SESSION_COOKIE   Value of the `luma.auth-session-key` cookie from a
                          logged-in browser session. Required for registration
                          and session checks.
    LUMA_API_BASE         Base URL of Luma's JSON API (default https://api.lu.ma).
    LUMA_WEB_BASE         Base URL of the Luma website (default https://lu.ma).
    LUMA_MCP_HEADLESS     Run the registration browser headless (default true).
    LUMA_BROWSER_PATH     Optional explicit Chromium executable path.
    LUMA_MCP_DEBUG_DIR    If set, failure screenshots are written here.
    LUMA_DEFAULT_NAME     Fallback name to fill into registration forms.
    LUMA_DEFAULT_EMAIL    Fallback email to fill into registration forms.
    """

    session_cookie: str = field(default_factory=lambda: os.environ.get("LUMA_SESSION_COOKIE", ""))
    api_base: str = field(default_factory=lambda: os.environ.get("LUMA_API_BASE", "https://api.lu.ma").rstrip("/"))
    web_base: str = field(default_factory=lambda: os.environ.get("LUMA_WEB_BASE", "https://lu.ma").rstrip("/"))
    headless: bool = field(default_factory=lambda: _env_bool("LUMA_MCP_HEADLESS", True))
    browser_path: str = field(default_factory=lambda: os.environ.get("LUMA_BROWSER_PATH", ""))
    debug_dir: str = field(default_factory=lambda: os.environ.get("LUMA_MCP_DEBUG_DIR", ""))
    default_name: str = field(default_factory=lambda: os.environ.get("LUMA_DEFAULT_NAME", ""))
    default_email: str = field(default_factory=lambda: os.environ.get("LUMA_DEFAULT_EMAIL", ""))


def load_config() -> Config:
    return Config()
