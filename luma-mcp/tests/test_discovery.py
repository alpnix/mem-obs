"""Offline tests for discovery: Luma's API is mocked with httpx.MockTransport."""

import json

import httpx
import pytest

from luma_mcp.config import Config
from luma_mcp.discovery import (
    DiscoveryError,
    check_session,
    get_event_details,
    list_calendar_events,
    scan_for_events,
    slug_from_url,
)

EVENT_RAW = {
    "api_id": "evt-abc123",
    "name": "AI Builders Meetup",
    "url": "ai-builders",
    "start_at": "2026-09-10T01:00:00.000Z",
    "end_at": "2026-09-10T04:00:00.000Z",
    "timezone": "America/Los_Angeles",
    "geo_address_info": {"city": "San Francisco", "address": "123 Market St"},
    "location_type": "offline",
    "spots_remaining": 42,
    "waitlist_enabled": True,
    "registration_requires_approval": True,
    "ticket_info": {"is_free": True},
}


def make_config() -> Config:
    return Config(session_cookie="", api_base="https://api.lu.ma", web_base="https://lu.ma")


def api_handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/url":
        slug = request.url.params["url"]
        if slug == "genai-sf":
            return httpx.Response(200, json={
                "kind": "calendar",
                "data": {"calendar": {"api_id": "cal-xyz", "name": "GenAI SF"}},
            })
        if slug == "ai-builders":
            return httpx.Response(200, json={
                "kind": "event",
                "data": {
                    "event": EVENT_RAW,
                    "hosts": [{"name": "GenAI Collective", "username": "genai"}],
                    "registration_questions": [
                        {"label": "What company do you work for?", "required": True,
                         "question_type": "text"},
                    ],
                    "description_mirror_text": "An evening of demos.",
                    "sold_out": False,
                    "guest_count": 120,
                },
            })
        return httpx.Response(404, json={"message": "not found"})
    if path == "/calendar/get-items":
        assert request.url.params["calendar_api_id"] == "cal-xyz"
        return httpx.Response(200, json={
            "entries": [{"event": EVENT_RAW}],
            "next_cursor": "cursor-2",
            "has_more": True,
        })
    if path == "/user/get-self":
        if "luma.auth-session-key=goodcookie" in request.headers.get("cookie", ""):
            return httpx.Response(200, json={"user": {"name": "Alp", "email": "a@b.com"}})
        return httpx.Response(401, json={"message": "unauthorized"})
    return httpx.Response(500)


@pytest.fixture
def client():
    return httpx.AsyncClient(transport=httpx.MockTransport(api_handler))


def test_slug_from_url():
    assert slug_from_url("https://lu.ma/genai-sf?tk=x") == "genai-sf"
    assert slug_from_url("https://luma.com/ai-builders") == "ai-builders"
    assert slug_from_url("genai-sf") == "genai-sf"
    with pytest.raises(DiscoveryError):
        slug_from_url("https://evil.example.com/genai-sf")


async def test_list_calendar_events(client):
    result = await list_calendar_events(make_config(), "https://lu.ma/genai-sf", client=client)
    assert result["source"] == "api"
    assert result["next_cursor"] == "cursor-2"
    (event,) = result["events"]
    assert event["name"] == "AI Builders Meetup"
    assert event["url"] == "https://lu.ma/ai-builders"
    assert event["approval_required"] is True
    assert event["price"] == "free"
    assert "San Francisco" in event["location"]


async def test_list_single_event_slug(client):
    result = await list_calendar_events(make_config(), "ai-builders", client=client)
    assert result["events"][0]["api_id"] == "evt-abc123"
    assert "single event" in result["note"]


async def test_get_event_details(client):
    details = await get_event_details(make_config(), "https://lu.ma/ai-builders", client=client)
    assert details["name"] == "AI Builders Meetup"
    assert details["description"] == "An evening of demos."
    assert details["hosts"] == [{"name": "GenAI Collective", "url": "https://lu.ma/genai"}]
    assert details["registration_questions"][0]["label"] == "What company do you work for?"
    assert details["guest_count"] == 120


async def test_page_fallback_when_api_down():
    next_data = {"props": {"pageProps": {"initialData": {
        "items": [{"event": EVENT_RAW}, {"event": {**EVENT_RAW, "api_id": "evt-def", "name": "Second"}}],
    }}}}
    html = f'<html><script id="__NEXT_DATA__" type="application/json">{json.dumps(next_data)}</script></html>'

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.lu.ma":
            return httpx.Response(503)
        return httpx.Response(200, text=html)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    result = await list_calendar_events(make_config(), "genai-sf", client=client)
    assert result["source"] == "page_fallback"
    assert {e["api_id"] for e in result["events"]} == {"evt-abc123", "evt-def"}


def test_scan_for_events_dedupes():
    tree = {"a": [EVENT_RAW, {"nested": EVENT_RAW}], "b": {"x": 1}}
    assert len(scan_for_events(tree)) == 1


async def test_check_session_valid(client):
    cfg = make_config()
    cfg.session_cookie = "goodcookie"
    result = await check_session(cfg, client=client)
    assert result["valid"] is True
    assert result["name"] == "Alp"


async def test_check_session_invalid(client):
    cfg = make_config()
    cfg.session_cookie = "expired"
    result = await check_session(cfg, client=client)
    assert result["valid"] is False
    assert "expired" in result["reason"]


async def test_check_session_missing():
    result = await check_session(make_config())
    assert result["valid"] is False
    assert "LUMA_SESSION_COOKIE" in result["reason"]
