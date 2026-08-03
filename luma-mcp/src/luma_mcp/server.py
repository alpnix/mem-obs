"""MCP server exposing Luma event discovery and registration tools."""

import json
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

try:  # MCP SDK 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # MCP SDK 1.x
    from mcp.server.fastmcp import FastMCP as _Server
from mcp.types import ToolAnnotations

from .config import load_config
from .discovery import (
    DiscoveryError,
    check_session,
    get_event_details,
    list_calendar_events,
)
from .registration import register_for_event

mcp = _Server(
    "luma_mcp",
    instructions=(
        "Tools for discovering Luma (lu.ma) events and registering the configured "
        "user for them. Discovery uses Luma's public JSON endpoints; registration "
        "drives a real browser with the user's session cookie because Luma has no "
        "attendee-side API. Always run luma_register with dry_run=true first to see "
        "the event's questions, then confirm with dry_run=false."
    ),
)


def _json(data) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False, default=str)


class Period(str, Enum):
    FUTURE = "future"
    PAST = "past"


class ListEventsInput(BaseModel):
    """Input for listing a calendar's events."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    calendar: str = Field(
        ...,
        description="Luma calendar URL or slug (e.g. 'https://lu.ma/genai-sf' or 'genai-sf'). "
                    "An event URL also works and returns that single event.",
        min_length=1, max_length=300,
    )
    period: Period = Field(default=Period.FUTURE, description="List 'future' (default) or 'past' events.")
    limit: int = Field(default=20, description="Max events per page.", ge=1, le=100)
    cursor: Optional[str] = Field(default=None, description="Pagination cursor from a previous call's next_cursor.")


class GetEventInput(BaseModel):
    """Input for fetching one event's details."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    event: str = Field(..., description="Luma event URL or slug (e.g. 'https://lu.ma/abc123').",
                       min_length=1, max_length=300)


class RegisterInput(BaseModel):
    """Input for registering for an event."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    event: str = Field(..., description="Luma event URL or slug to register for.",
                       min_length=1, max_length=300)
    answers: dict[str, str] = Field(
        default_factory=dict,
        description="Answers to registration questions, keyed by (a substring of) the question "
                    "label, e.g. {'company': 'Acme', 'linkedin': 'https://...'}. For checkboxes "
                    "use 'yes'/'no'; for dropdowns pass the option text.",
    )
    dry_run: bool = Field(
        default=True,
        description="true (default): open the form, report questions and what would be filled, "
                    "submit NOTHING. false: actually submit the registration.",
    )


@mcp.tool(
    name="luma_list_events",
    annotations=ToolAnnotations(
        title="List Luma Calendar Events",
        readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True,
    ),
)
async def luma_list_events(params: ListEventsInput) -> str:
    """List events on a Luma calendar for discovery.

    Resolves the calendar slug via Luma's public JSON API and returns upcoming
    (or past) events with name, url, start/end time, location, price,
    spots_remaining, and approval_required. Falls back to scraping the page's
    embedded JSON if the API is unavailable (source: 'page_fallback').

    Returns JSON: {"events": [...], "next_cursor": str|null, "has_more": bool, "source": str}.
    Pass next_cursor back as 'cursor' to page through large calendars.
    """
    cfg = load_config()
    try:
        result = await list_calendar_events(
            cfg, params.calendar, period=params.period.value,
            limit=params.limit, cursor=params.cursor,
        )
        if not result["events"]:
            result["note"] = result.get("note") or (
                f"No {params.period.value} events found on '{params.calendar}'."
            )
        return _json(result)
    except DiscoveryError as exc:
        return f"Error: {exc}"
    except Exception as exc:  # noqa: BLE001
        return (
            f"Error: could not list events for '{params.calendar}' "
            f"({type(exc).__name__}: {exc}). Check the calendar URL is public."
        )


@mcp.tool(
    name="luma_get_event",
    annotations=ToolAnnotations(
        title="Get Luma Event Details",
        readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True,
    ),
)
async def luma_get_event(params: GetEventInput) -> str:
    """Fetch full details for a single Luma event.

    Returns JSON with name, url, start_at/end_at/timezone, location, price,
    description, hosts, sold_out, spots_remaining, approval_required, and
    registration_questions (label/required/type/options) when Luma exposes
    them. Use before luma_register to know which answers to prepare — but note
    some events only reveal questions in the registration form itself, which
    luma_register dry_run=true will report.
    """
    cfg = load_config()
    try:
        return _json(await get_event_details(cfg, params.event))
    except DiscoveryError as exc:
        return f"Error: {exc}"
    except Exception as exc:  # noqa: BLE001
        return (
            f"Error: could not load event '{params.event}' "
            f"({type(exc).__name__}: {exc}). Check the URL is a public Luma event."
        )


@mcp.tool(
    name="luma_check_session",
    annotations=ToolAnnotations(
        title="Check Luma Login Session",
        readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True,
    ),
)
async def luma_check_session() -> str:
    """Verify that the configured LUMA_SESSION_COOKIE is a valid logged-in session.

    Returns JSON {"valid": true|false|null, ...}. valid=true includes the account
    name/email when available; valid=false includes the reason (missing or expired
    cookie); valid=null means verification was inconclusive — the browser-based
    luma_register dry run is the authoritative check.
    """
    cfg = load_config()
    return _json(await check_session(cfg))


@mcp.tool(
    name="luma_register",
    annotations=ToolAnnotations(
        title="Register for a Luma Event",
        readOnlyHint=False, destructiveHint=False, idempotentHint=True, openWorldHint=True,
    ),
)
async def luma_register(params: RegisterInput) -> str:
    """Register the configured user for a Luma event via browser automation.

    Opens the event page in Chromium with the user's session cookie, clicks the
    register button ('Register' / 'Request to Join' / 'Join Waitlist' / ...),
    fills any registration questions from 'answers' (question labels are matched
    case-insensitively by substring), and submits.

    ALWAYS call with dry_run=true first: it reports the button, the questions,
    what would be filled, and any missing required answers — without submitting.
    Then call again with dry_run=false and complete answers to submit.

    Returns JSON {"status": ..., "detail": ..., ...}. Statuses: 'registered',
    'pending_approval', 'waitlisted' (success); 'dry_run_ok'; 'needs_input'
    (missing required answers — nothing submitted); 'closed', 'not_signed_in',
    'button_not_found', 'unknown', 'error' (with diagnostics and, when
    LUMA_MCP_DEBUG_DIR is set, a screenshot path).

    Requires LUMA_SESSION_COOKIE and an installed Playwright Chromium
    ('playwright install chromium'). Registering is reversible on the event
    page, and re-running on an already-registered event is a no-op.
    """
    cfg = load_config()
    slug_url = params.event if params.event.startswith("http") else f"{cfg.web_base}/{params.event}"
    result = await register_for_event(cfg, slug_url, answers=params.answers, dry_run=params.dry_run)
    return _json(result)


def main() -> None:
    """Entry point: run the server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
