"""Browser-driven event registration.

Luma has no public endpoint for registering *yourself* for someone else's
event, so this module drives a real Chromium page with Playwright, logged in
via the user's `luma.auth-session-key` session cookie. Because it automates
the website UI rather than a stable API, everything here is written
defensively: state is detected from visible text, failures return diagnostics
(and a screenshot when LUMA_MCP_DEBUG_DIR is set) instead of raising.
"""

import os
import re
import time
from typing import Any, Optional

from playwright.async_api import Locator, Page, TimeoutError as PlaywrightTimeout, async_playwright

from .config import Config

SESSION_COOKIE_NAME = "luma.auth-session-key"
COOKIE_DOMAINS = (".lu.ma", ".luma.com")

REGISTER_BUTTON_RE = re.compile(
    r"^(one.?click )?(register|request to join|get ticket|buy ticket|rsvp|join waitlist|apply)\b",
    re.IGNORECASE,
)
SUBMIT_BUTTON_RE = re.compile(
    r"^(register|request to join|submit|confirm|get ticket|buy ticket|rsvp|join waitlist|apply|continue)\b",
    re.IGNORECASE,
)

ALREADY_IN_RE = re.compile(r"you.re in|you are in\b", re.IGNORECASE)
PENDING_RE = re.compile(r"pending approval|approval pending|request(ed)? to join.*pending", re.IGNORECASE)
WAITLISTED_RE = re.compile(r"on the waitlist|you.re waitlisted", re.IGNORECASE)
CLOSED_RE = re.compile(
    r"registration (is )?closed|sold out|event (is )?full|this event has ended|past event",
    re.IGNORECASE,
)
SIGNED_OUT_RE = re.compile(r"sign in|log in to register", re.IGNORECASE)

STATUS_PATTERNS = [
    ("registered", ALREADY_IN_RE),
    ("pending_approval", PENDING_RE),
    ("waitlisted", WAITLISTED_RE),
    ("closed", CLOSED_RE),
]


class RegistrationOutcome(dict):
    """Plain dict subclass so results serialize directly to JSON."""


async def register_for_event(cfg: Config, event_url: str, answers: Optional[dict[str, str]] = None,
                             dry_run: bool = True, timeout_ms: int = 30000) -> dict[str, Any]:
    """Open the event page, click through registration, fill questions, submit.

    Returns a dict with at minimum {'status': ..., 'detail': ...}. Statuses:
    registered | pending_approval | waitlisted | dry_run_ok | needs_input |
    closed | not_signed_in | button_not_found | unknown | error
    """
    answers = answers or {}
    if not cfg.session_cookie:
        return {
            "status": "error",
            "detail": "LUMA_SESSION_COOKIE is not set; registration requires a logged-in "
                      "session. See the README for how to copy the cookie.",
        }

    async with async_playwright() as pw:
        launch_kwargs: dict[str, Any] = {"headless": cfg.headless}
        if cfg.browser_path:
            launch_kwargs["executable_path"] = cfg.browser_path
        browser = await pw.chromium.launch(**launch_kwargs)
        try:
            context = await browser.new_context()
            await context.add_cookies([
                {
                    "name": SESSION_COOKIE_NAME,
                    "value": cfg.session_cookie,
                    "domain": domain,
                    "path": "/",
                    "secure": True,
                    "httpOnly": True,
                    "sameSite": "Lax",
                }
                for domain in COOKIE_DOMAINS
            ])
            page = await context.new_page()
            page.set_default_timeout(timeout_ms)
            try:
                await page.goto(event_url, wait_until="domcontentloaded")
                await page.wait_for_load_state("networkidle", timeout=10000)
            except PlaywrightTimeout:
                pass  # pages with long-polling never go idle; proceed with what loaded

            return await _drive_registration(cfg, page, answers, dry_run)
        except Exception as exc:  # noqa: BLE001 — surface anything to the agent
            shot = await _maybe_screenshot(cfg, browser)
            result: dict[str, Any] = {
                "status": "error",
                "detail": f"{type(exc).__name__}: {exc}",
            }
            if shot:
                result["screenshot"] = shot
            return result
        finally:
            await browser.close()


async def _drive_registration(cfg: Config, page: Page, answers: dict[str, str],
                              dry_run: bool) -> dict[str, Any]:
    body_text = await _body_text(page)

    status = _detect_status(body_text)
    if status:
        return {"status": status, "detail": _status_detail(status), "event_url": page.url}

    button = await _find_register_button(page)
    if button is None:
        result = {
            "status": "button_not_found",
            "detail": "No registration button found on the page. The event may be "
                      "invite-only, ended, or Luma changed its page layout.",
            "event_url": page.url,
            "page_excerpt": body_text[:600],
        }
        shot = await _maybe_screenshot(cfg, page)
        if shot:
            result["screenshot"] = shot
        return result

    button_label = (await button.inner_text()).strip()
    await button.click()
    await page.wait_for_timeout(1500)

    # Clicking may finish registration outright (one-click) or open a modal.
    body_text = await _body_text(page)
    status = _detect_status(body_text)
    if status in {"registered", "pending_approval", "waitlisted"}:
        return {"status": status, "detail": _status_detail(status), "event_url": page.url}

    if SIGNED_OUT_RE.search(body_text) and await _has_visible_email_login(page):
        return {
            "status": "not_signed_in",
            "detail": "Luma is asking to sign in — the session cookie was not accepted. "
                      "Refresh LUMA_SESSION_COOKIE from a logged-in browser.",
            "event_url": page.url,
        }

    form_scope = await _modal_scope(page)
    fields = await _collect_fields(form_scope)
    filled, unanswered_required = await _fill_fields(cfg, fields, answers)

    if dry_run:
        return {
            "status": "dry_run_ok",
            "detail": "Dry run: registration was NOT submitted. Call again with "
                      "dry_run=false to submit.",
            "event_url": page.url,
            "register_button": button_label,
            "questions": [f["label"] for f in fields],
            "would_fill": filled,
            "missing_required": unanswered_required,
        }

    if unanswered_required:
        return {
            "status": "needs_input",
            "detail": "Required registration questions have no matching answer; "
                      "nothing was submitted. Pass answers keyed by question label.",
            "event_url": page.url,
            "missing_required": unanswered_required,
            "questions": [f["label"] for f in fields],
        }

    submit = await _find_submit_button(form_scope, page)
    if submit is None:
        result = {
            "status": "unknown",
            "detail": "Opened the registration form but found no submit button.",
            "event_url": page.url,
            "questions": [f["label"] for f in fields],
        }
        shot = await _maybe_screenshot(cfg, page)
        if shot:
            result["screenshot"] = shot
        return result

    await submit.click()
    final_status = await _await_confirmation(page)
    result = {
        "status": final_status,
        "detail": _status_detail(final_status),
        "event_url": page.url,
        "submitted_answers": filled,
    }
    if final_status == "unknown":
        result["page_excerpt"] = (await _body_text(page))[:600]
        shot = await _maybe_screenshot(cfg, page)
        if shot:
            result["screenshot"] = shot
    return result


def _detect_status(body_text: str) -> Optional[str]:
    for status, pattern in STATUS_PATTERNS:
        if pattern.search(body_text):
            return status
    return None


def _status_detail(status: str) -> str:
    return {
        "registered": "You're in — registration confirmed.",
        "pending_approval": "Request submitted — the host must approve it.",
        "waitlisted": "You're on the waitlist.",
        "closed": "Registration is closed (sold out, full, or the event ended).",
        "unknown": "Submitted, but no confirmation text was detected — verify on the "
                   "event page before assuming it worked.",
    }.get(status, status)


async def _body_text(page: Page) -> str:
    try:
        return await page.locator("body").inner_text(timeout=5000)
    except PlaywrightTimeout:
        return ""


async def _find_register_button(page: Page) -> Optional[Locator]:
    buttons = page.get_by_role("button")
    count = await buttons.count()
    for i in range(count):
        candidate = buttons.nth(i)
        try:
            if not await candidate.is_visible():
                continue
            label = (await candidate.inner_text()).strip()
        except PlaywrightTimeout:
            continue
        if REGISTER_BUTTON_RE.match(label):
            return candidate
    return None


async def _modal_scope(page: Page):
    """Prefer an open dialog; fall back to the whole page."""
    for selector in ("[role=dialog]", ".lux-modal", "[class*=modal]"):
        modal = page.locator(selector).last
        try:
            if await modal.count() and await modal.is_visible():
                return modal
        except PlaywrightTimeout:
            continue
    return page.locator("body")


async def _collect_fields(scope) -> list[dict[str, Any]]:
    """Collect labeled inputs/textareas/selects/checkboxes inside the form scope."""
    fields: list[dict[str, Any]] = []
    controls = scope.locator("input:not([type=hidden]), textarea, select")
    count = await controls.count()
    for i in range(count):
        control = controls.nth(i)
        try:
            if not await control.is_visible():
                continue
            label = await _label_for(scope, control)
            input_type = (await control.get_attribute("type")) or (
                await control.evaluate("el => el.tagName.toLowerCase()")
            )
            required = (
                await control.get_attribute("required") is not None
                or (await control.get_attribute("aria-required")) == "true"
            )
            value = await control.input_value() if input_type not in {"checkbox", "radio", "select"} else ""
        except PlaywrightTimeout:
            continue
        fields.append({
            "control": control,
            "label": label,
            "type": input_type,
            "required": required,
            "prefilled": bool(value.strip()) if isinstance(value, str) else False,
        })
    return fields


async def _label_for(scope, control: Locator) -> str:
    for getter in (
        lambda: control.get_attribute("aria-label"),
        lambda: control.get_attribute("placeholder"),
        lambda: control.get_attribute("name"),
    ):
        try:
            value = await getter()
        except PlaywrightTimeout:
            value = None
        if value and value.strip():
            return value.strip()
    try:
        control_id = await control.get_attribute("id")
        if control_id:
            label = scope.locator(f'label[for="{control_id}"]')
            if await label.count():
                return (await label.first.inner_text()).strip()
        wrapping = control.locator("xpath=ancestor::label[1]")
        if await wrapping.count():
            return (await wrapping.first.inner_text()).strip()
    except PlaywrightTimeout:
        pass
    return "(unlabeled field)"


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", "", text.lower()).strip()


def _match_answer(label: str, answers: dict[str, str]) -> Optional[str]:
    norm_label = _normalize(label)
    for key, value in answers.items():
        norm_key = _normalize(key)
        if norm_key and (norm_key in norm_label or norm_label in norm_key):
            return value
    return None


async def _fill_fields(cfg: Config, fields: list[dict[str, Any]],
                       answers: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    """Fill each field from answers (with name/email fallbacks). Returns (filled, missing_required)."""
    filled: dict[str, str] = {}
    missing_required: list[str] = []
    for field in fields:
        label, control = field["label"], field["control"]
        answer = _match_answer(label, answers)
        norm = _normalize(label)
        if answer is None and not field["prefilled"]:
            if "email" in norm and cfg.default_email:
                answer = cfg.default_email
            elif "name" in norm and cfg.default_name:
                answer = cfg.default_name
        if answer is None:
            if field["required"] and not field["prefilled"]:
                missing_required.append(label)
            continue
        try:
            if field["type"] == "checkbox":
                if answer.strip().lower() in {"1", "true", "yes", "on"}:
                    await control.check()
                    filled[label] = "checked"
            elif field["type"] == "select":
                await control.select_option(label=answer)
                filled[label] = answer
            else:
                await control.fill(answer)
                filled[label] = answer
        except PlaywrightTimeout:
            missing_required.append(f"{label} (could not fill)")
    return filled, missing_required


async def _find_submit_button(scope, page: Page) -> Optional[Locator]:
    for locator in (scope.locator("button[type=submit]"), scope.get_by_role("button")):
        count = await locator.count()
        for i in range(count):
            candidate = locator.nth(i)
            try:
                if not await candidate.is_visible() or not await candidate.is_enabled():
                    continue
                label = (await candidate.inner_text()).strip()
            except PlaywrightTimeout:
                continue
            if SUBMIT_BUTTON_RE.match(label):
                return candidate
    return None


async def _await_confirmation(page: Page, wait_ms: int = 15000) -> str:
    deadline = time.monotonic() + wait_ms / 1000
    while time.monotonic() < deadline:
        status = _detect_status(await _body_text(page))
        if status in {"registered", "pending_approval", "waitlisted"}:
            return status
        await page.wait_for_timeout(500)
    return "unknown"


async def _maybe_screenshot(cfg: Config, page_or_browser) -> Optional[str]:
    if not cfg.debug_dir:
        return None
    try:
        os.makedirs(cfg.debug_dir, exist_ok=True)
        path = os.path.join(cfg.debug_dir, f"luma-mcp-{int(time.time())}.png")
        page = page_or_browser
        if hasattr(page_or_browser, "contexts"):  # a Browser, not a Page
            contexts = page_or_browser.contexts
            if not contexts or not contexts[0].pages:
                return None
            page = contexts[0].pages[0]
        await page.screenshot(path=path, full_page=True)
        return path
    except Exception:  # noqa: BLE001 — diagnostics must never mask the real error
        return None
