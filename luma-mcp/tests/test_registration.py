"""Offline tests for the Playwright registration flow.

They drive the real Chromium against a local fixture page that mimics a Luma
event page (register button -> modal with questions -> confirmation), so the
whole click/fill/submit pipeline is exercised without touching lu.ma.
"""

from pathlib import Path

import pytest

from luma_mcp.config import Config
from luma_mcp.registration import register_for_event

FIXTURE_URL = (Path(__file__).parent / "fixtures" / "event_page.html").as_uri()


def make_config(**overrides) -> Config:
    defaults = dict(
        session_cookie="dummy-cookie",
        default_name="Test User",
        default_email="test@example.com",
        headless=True,
    )
    defaults.update(overrides)
    return Config(**defaults)


async def test_missing_cookie_is_an_error():
    result = await register_for_event(make_config(session_cookie=""), FIXTURE_URL)
    assert result["status"] == "error"
    assert "LUMA_SESSION_COOKIE" in result["detail"]


async def test_dry_run_reports_questions_without_submitting():
    result = await register_for_event(
        make_config(), FIXTURE_URL, answers={"company": "Acme"}, dry_run=True
    )
    assert result["status"] == "dry_run_ok"
    assert result["register_button"] == "Request to Join"
    assert "What company do you work for?" in result["questions"]
    assert result["would_fill"]["Name"] == "Test User"
    assert result["would_fill"]["Email"] == "test@example.com"
    assert result["would_fill"]["What company do you work for?"] == "Acme"
    # required consent checkbox has no answer -> reported, not submitted
    assert any("code of conduct" in q for q in result["missing_required"])


async def test_full_registration_submits_and_confirms():
    result = await register_for_event(
        make_config(),
        FIXTURE_URL,
        answers={"company": "Acme", "code of conduct": "yes"},
        dry_run=False,
    )
    assert result["status"] == "pending_approval"
    assert result["submitted_answers"]["What company do you work for?"] == "Acme"
    assert result["submitted_answers"]["I agree to the code of conduct"] == "checked"


async def test_refuses_to_submit_with_missing_required():
    result = await register_for_event(
        make_config(), FIXTURE_URL, answers={"company": "Acme"}, dry_run=False
    )
    assert result["status"] == "needs_input"
    assert any("code of conduct" in q for q in result["missing_required"])


@pytest.mark.parametrize(
    "body,expected",
    [
        ("<h1>Big Event</h1><p>Sold Out</p>", "closed"),
        ("<h1>Big Event</h1><p>You&rsquo;re In</p><p>See you there!</p>", "registered"),
        ("<h1>Big Event</h1><p>No button here</p>", "button_not_found"),
    ],
)
async def test_page_states(body: str, expected: str):
    url = "data:text/html," + body
    result = await register_for_event(make_config(), url, dry_run=False)
    assert result["status"] == expected
