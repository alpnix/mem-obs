"""Event discovery against Luma's public JSON endpoints.

Luma has no official attendee-side API, so discovery uses the same
unauthenticated JSON endpoints the lu.ma website itself calls:

  GET {api}/url?url=<slug>                    -> resolve a slug to a calendar/event entity
  GET {api}/calendar/get-items?...            -> paginated events for a calendar

If those endpoints change, `fetch_next_data` falls back to parsing the
`__NEXT_DATA__` JSON blob embedded in the page HTML and scanning it for
event-shaped objects.
"""

import json
import re
from typing import Any, AsyncIterator, Optional
from urllib.parse import urlparse

import httpx

from .config import Config

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

NEXT_DATA_RE = re.compile(
    r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL
)

LUMA_HOSTS = {"lu.ma", "www.lu.ma", "luma.com", "www.luma.com"}


class DiscoveryError(Exception):
    """Raised when Luma data cannot be fetched or parsed."""


def slug_from_url(url_or_slug: str) -> str:
    """Extract the Luma slug from a full URL, or pass a bare slug through.

    'https://lu.ma/my-event?tk=x' -> 'my-event'; 'my-event' -> 'my-event'.
    """
    value = url_or_slug.strip()
    if "://" not in value and "/" not in value:
        return value
    parsed = urlparse(value if "://" in value else f"https://{value}")
    if parsed.hostname and parsed.hostname.lower() not in LUMA_HOSTS:
        raise DiscoveryError(
            f"'{url_or_slug}' is not a lu.ma/luma.com URL. "
            "Pass a Luma event/calendar URL or its bare slug."
        )
    slug = parsed.path.strip("/").split("/")[0]
    if not slug:
        raise DiscoveryError(f"Could not extract a slug from '{url_or_slug}'.")
    return slug


def _client(cfg: Config) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        headers={"user-agent": USER_AGENT, "accept": "application/json"},
        timeout=30.0,
        follow_redirects=True,
    )


async def _get_json(cfg: Config, url: str, params: Optional[dict] = None,
                    client: Optional[httpx.AsyncClient] = None) -> Any:
    async def do(c: httpx.AsyncClient) -> Any:
        resp = await c.get(url, params=params)
        resp.raise_for_status()
        return resp.json()

    if client is not None:
        return await do(client)
    async with _client(cfg) as c:
        return await do(c)


async def fetch_entity(cfg: Config, slug: str,
                       client: Optional[httpx.AsyncClient] = None) -> dict:
    """Resolve a slug via GET /url. Returns {'kind': 'event'|'calendar'|..., 'data': {...}}."""
    data = await _get_json(cfg, f"{cfg.api_base}/url", params={"url": slug}, client=client)
    if not isinstance(data, dict) or "kind" not in data:
        raise DiscoveryError(f"Unexpected response resolving slug '{slug}'.")
    return data


async def fetch_calendar_items(cfg: Config, calendar_api_id: str, period: str = "future",
                               limit: int = 20, cursor: Optional[str] = None,
                               client: Optional[httpx.AsyncClient] = None) -> dict:
    """Fetch one page of a calendar's events via GET /calendar/get-items."""
    params: dict[str, Any] = {
        "calendar_api_id": calendar_api_id,
        "period": period,
        "pagination_limit": limit,
    }
    if cursor:
        params["pagination_cursor"] = cursor
    return await _get_json(cfg, f"{cfg.api_base}/calendar/get-items", params=params, client=client)


async def fetch_next_data(cfg: Config, page_url: str,
                          client: Optional[httpx.AsyncClient] = None) -> dict:
    """Fallback: fetch a lu.ma page and parse its embedded __NEXT_DATA__ JSON."""
    async def do(c: httpx.AsyncClient) -> dict:
        resp = await c.get(page_url, headers={"accept": "text/html"})
        resp.raise_for_status()
        match = NEXT_DATA_RE.search(resp.text)
        if not match:
            raise DiscoveryError(f"No __NEXT_DATA__ blob found on {page_url}.")
        return json.loads(match.group(1))

    if client is not None:
        return await do(client)
    async with _client(cfg) as c:
        return await do(c)


def _looks_like_event(obj: Any) -> bool:
    return (
        isinstance(obj, dict)
        and isinstance(obj.get("api_id"), str)
        and obj["api_id"].startswith("evt-")
        and "name" in obj
        and "start_at" in obj
    )


def scan_for_events(node: Any, found: Optional[dict[str, dict]] = None) -> list[dict]:
    """Recursively scan arbitrary JSON (e.g. __NEXT_DATA__) for event-shaped dicts."""
    if found is None:
        found = {}
    if _looks_like_event(node):
        found.setdefault(node["api_id"], node)
    if isinstance(node, dict):
        for value in node.values():
            scan_for_events(value, found)
    elif isinstance(node, list):
        for item in node:
            scan_for_events(item, found)
    return list(found.values())


def normalize_event(raw: dict, web_base: str = "https://lu.ma") -> dict:
    """Reduce a raw Luma event object to the fields agents actually need."""
    geo = raw.get("geo_address_info") or {}
    location = None
    if raw.get("location_type") == "offline" or geo:
        location = ", ".join(
            p for p in [geo.get("address"), geo.get("city_state"), geo.get("city")] if p
        ) or geo.get("full_address") or None
    elif raw.get("virtual_info") or raw.get("location_type") in {"online", "virtual"}:
        location = "online"

    url = raw.get("url")
    if url and not url.startswith("http"):
        url = f"{web_base}/{url.lstrip('/')}"

    return {
        "api_id": raw.get("api_id"),
        "name": raw.get("name"),
        "url": url,
        "start_at": raw.get("start_at"),
        "end_at": raw.get("end_at"),
        "timezone": raw.get("timezone"),
        "location": location,
        "spots_remaining": raw.get("spots_remaining"),
        "waitlist_enabled": raw.get("waitlist_enabled"),
        "approval_required": raw.get("registration_requires_approval")
        if "registration_requires_approval" in raw
        else raw.get("approval_required"),
        "price": _normalize_price(raw),
        "cover_url": raw.get("cover_url"),
    }


def _normalize_price(raw: dict) -> Optional[str]:
    ticket_info = raw.get("ticket_info") or {}
    if ticket_info.get("is_free") or raw.get("is_free"):
        return "free"
    price = ticket_info.get("price") or raw.get("price")
    if isinstance(price, dict):
        cents = price.get("cents")
        currency = (price.get("currency") or "usd").upper()
        if isinstance(cents, (int, float)):
            return f"{cents / 100:.2f} {currency}"
    if ticket_info.get("max_price") or ticket_info.get("min_price"):
        return "paid"
    return None


async def list_calendar_events(cfg: Config, calendar: str, period: str = "future",
                               limit: int = 20, cursor: Optional[str] = None,
                               client: Optional[httpx.AsyncClient] = None) -> dict:
    """List events for a calendar URL/slug. Returns {'events': [...], 'next_cursor', 'source'}."""
    slug = slug_from_url(calendar)
    try:
        entity = await fetch_entity(cfg, slug, client=client)
        kind = entity.get("kind")
        data = entity.get("data") or {}
        if kind == "event":
            return {
                "events": [normalize_event(_event_payload(data), cfg.web_base)],
                "next_cursor": None,
                "source": "api",
                "note": f"'{slug}' is a single event, not a calendar.",
            }
        calendar_api_id = _calendar_api_id(data)
        if not calendar_api_id:
            raise DiscoveryError(f"Could not find a calendar id for '{slug}' (kind={kind}).")
        page = await fetch_calendar_items(
            cfg, calendar_api_id, period=period, limit=limit, cursor=cursor, client=client
        )
        entries = page.get("entries") or page.get("items") or []
        events = []
        for entry in entries:
            raw = entry.get("event") if isinstance(entry, dict) and "event" in entry else entry
            if isinstance(raw, dict):
                events.append(normalize_event(raw, cfg.web_base))
        return {
            "events": events,
            "next_cursor": page.get("next_cursor"),
            "has_more": page.get("has_more"),
            "source": "api",
        }
    except (httpx.HTTPError, DiscoveryError, json.JSONDecodeError):
        next_data = await fetch_next_data(cfg, f"{cfg.web_base}/{slug}", client=client)
        events = [normalize_event(e, cfg.web_base) for e in scan_for_events(next_data)]
        events.sort(key=lambda e: e.get("start_at") or "")
        return {
            "events": events[:limit],
            "next_cursor": None,
            "source": "page_fallback",
            "note": "Luma's JSON API was unavailable; events were scraped from the page HTML "
                    "(no pagination, ordering best-effort).",
        }


def _event_payload(data: dict) -> dict:
    """GET /url event responses nest the event under data['event'] or inline."""
    if isinstance(data.get("event"), dict):
        return data["event"]
    return data


def _calendar_api_id(data: dict) -> Optional[str]:
    calendar = data.get("calendar") if isinstance(data.get("calendar"), dict) else data
    for key in ("api_id", "calendar_api_id"):
        value = calendar.get(key)
        if isinstance(value, str) and value.startswith("cal-"):
            return value
    # Last resort: any cal- id anywhere in the payload
    match = re.search(r'"(cal-[A-Za-z0-9]+)"', json.dumps(data))
    return match.group(1) if match else None


async def get_event_details(cfg: Config, event: str,
                            client: Optional[httpx.AsyncClient] = None) -> dict:
    """Full details for one event URL/slug, including registration questions if exposed."""
    slug = slug_from_url(event)
    try:
        entity = await fetch_entity(cfg, slug, client=client)
        if entity.get("kind") != "event":
            raise DiscoveryError(
                f"'{slug}' resolved to kind '{entity.get('kind')}', not an event. "
                "Use luma_list_events for calendars."
            )
        data = entity.get("data") or {}
        source = "api"
    except (httpx.HTTPError, json.JSONDecodeError):
        data = await fetch_next_data(cfg, f"{cfg.web_base}/{slug}")
        candidates = scan_for_events(data)
        if not candidates:
            raise DiscoveryError(f"Could not load event data for '{slug}'.")
        data = {"event": candidates[0]}
        source = "page_fallback"

    raw = _event_payload(data)
    details = normalize_event(raw, cfg.web_base)
    details["source"] = source
    details["description"] = _first_str(
        data.get("description_mirror_text"), raw.get("description"),
        data.get("description"),
    )
    details["hosts"] = [
        {"name": h.get("name"), "url": f"{cfg.web_base}/{h.get('username')}" if h.get("username") else None}
        for h in (data.get("hosts") or raw.get("hosts") or [])
        if isinstance(h, dict)
    ]
    questions = data.get("registration_questions") or raw.get("registration_questions") or []
    details["registration_questions"] = [
        {
            "label": q.get("label") or q.get("question"),
            "required": bool(q.get("required")),
            "type": q.get("question_type") or q.get("type"),
            "options": q.get("options"),
        }
        for q in questions
        if isinstance(q, dict)
    ]
    details["sold_out"] = data.get("sold_out", raw.get("sold_out"))
    details["guest_count"] = data.get("guest_count", raw.get("guest_count"))
    return details


def _first_str(*values: Any) -> Optional[str]:
    for v in values:
        if isinstance(v, str) and v.strip():
            return v
    return None


async def check_session(cfg: Config, client: Optional[httpx.AsyncClient] = None) -> dict:
    """Best-effort check that LUMA_SESSION_COOKIE is a valid logged-in session."""
    if not cfg.session_cookie:
        return {
            "valid": False,
            "reason": "LUMA_SESSION_COOKIE is not set. Copy the 'luma.auth-session-key' "
                      "cookie from a logged-in lu.ma browser session (see README).",
        }
    cookie_header = f"luma.auth-session-key={cfg.session_cookie}"
    candidates = ["/user/get-self", "/auth/get-self", "/user/get-self-info"]
    last_status: Optional[int] = None
    for path in candidates:
        try:
            async def do(c: httpx.AsyncClient) -> httpx.Response:
                return await c.get(f"{cfg.api_base}{path}", headers={"cookie": cookie_header})

            if client is not None:
                resp = await do(client)
            else:
                async with _client(cfg) as c:
                    resp = await do(c)
            last_status = resp.status_code
            if resp.status_code == 200:
                body = resp.json()
                user = body.get("user") if isinstance(body, dict) else None
                user = user if isinstance(user, dict) else (body if isinstance(body, dict) else {})
                return {
                    "valid": True,
                    "endpoint": path,
                    "name": user.get("name"),
                    "email": user.get("email"),
                }
            if resp.status_code in (401, 403):
                return {
                    "valid": False,
                    "reason": f"Luma rejected the session cookie (HTTP {resp.status_code}). "
                              "It has likely expired — copy a fresh 'luma.auth-session-key' value.",
                }
        except (httpx.HTTPError, json.JSONDecodeError):
            continue
    return {
        "valid": None,
        "reason": "Could not verify the cookie against Luma's API "
                  f"(last status: {last_status}). The cookie may still work; "
                  "try luma_register with dry_run=true, which reports the logged-in state "
                  "as seen by the browser.",
    }
