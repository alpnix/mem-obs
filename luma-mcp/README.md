# luma-mcp

MCP server for [Luma](https://lu.ma) events: **discover** events from public
calendars and **register** ("apply") for them from your LLM.

Luma's official API is host-side only — there is no attendee-side endpoint for
registering yourself for someone else's event. This server therefore uses two
mechanisms:

| Capability | Mechanism |
|---|---|
| Discovery (`luma_list_events`, `luma_get_event`) | Luma's public, unauthenticated JSON endpoints (the same ones the lu.ma website calls), with an HTML `__NEXT_DATA__` fallback |
| Registration (`luma_register`, `luma_check_session`) | Playwright-driven Chromium logged in with **your own** session cookie |

> ⚠️ Both mechanisms ride on unofficial surfaces. They can break when Luma
> changes its site, and automating registration may violate Luma's Terms of
> Service — use with your own account, at human-ish rates, at your own risk.
> Bulk or spammy registration will likely get your account rate-limited or
> banned.

## Tools

- **`luma_list_events`** — list future/past events on a calendar
  (`calendar` = URL or slug, with `limit`/`cursor` pagination).
- **`luma_get_event`** — full details for one event: times, location, price,
  hosts, description, approval/waitlist flags, and registration questions when
  Luma exposes them.
- **`luma_check_session`** — verify your session cookie is still valid.
- **`luma_register`** — open the event page in a real browser, click
  Register / Request to Join / Join Waitlist, fill registration questions from
  `answers`, and submit. **Defaults to `dry_run=true`**, which reports the
  questions and what would be filled without submitting; call again with
  `dry_run=false` to actually register.

## Setup

1. **Install** (Python ≥ 3.10):

   ```bash
   pip install /path/to/luma-mcp        # or: uv tool install /path/to/luma-mcp
   playwright install chromium
   ```

2. **Get your session cookie.** In a browser where you're logged in to lu.ma:
   DevTools → Application (Firefox: Storage) → Cookies → `https://lu.ma` →
   copy the value of **`luma.auth-session-key`**. Treat it like a password —
   anyone holding it *is* you on Luma. It expires eventually; re-copy when
   `luma_check_session` reports it invalid.

3. **Register the server** with your MCP client. Claude Code:

   ```bash
   claude mcp add luma -e LUMA_SESSION_COOKIE=<cookie-value> -- luma-mcp
   ```

   Or in JSON config (Claude Desktop etc.):

   ```json
   {
     "mcpServers": {
       "luma": {
         "command": "luma-mcp",
         "env": {
           "LUMA_SESSION_COOKIE": "<cookie-value>",
           "LUMA_DEFAULT_NAME": "Your Name",
           "LUMA_DEFAULT_EMAIL": "you@example.com"
         }
       }
     }
   }
   ```

### Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `LUMA_SESSION_COOKIE` | — | `luma.auth-session-key` value; required for registration |
| `LUMA_DEFAULT_NAME` / `LUMA_DEFAULT_EMAIL` | — | Fallbacks for name/email form fields |
| `LUMA_MCP_HEADLESS` | `true` | Set `false` to watch the browser work |
| `LUMA_BROWSER_PATH` | — | Explicit Chromium executable (skips Playwright's download) |
| `LUMA_MCP_DEBUG_DIR` | — | Directory for failure screenshots |
| `LUMA_API_BASE` / `LUMA_WEB_BASE` | `https://api.lu.ma` / `https://lu.ma` | Override if Luma migrates hosts |

## Typical flow

```
luma_list_events(calendar="https://lu.ma/genai-sf")
luma_get_event(event="https://lu.ma/abc123")
luma_register(event="https://lu.ma/abc123")                     # dry run: see questions
luma_register(event="https://lu.ma/abc123", dry_run=false,
              answers={"company": "Acme", "why do you want to attend": "..."})
```

Registration statuses: `registered`, `pending_approval`, `waitlisted`,
`dry_run_ok`, `needs_input` (missing required answers — nothing submitted),
`closed`, `not_signed_in`, `button_not_found`, `unknown`, `error`.

## Development

```bash
pip install -e ".[dev]"
playwright install chromium
pytest
```

Tests run fully offline: discovery is tested against `httpx.MockTransport`
fixtures and registration against a local fixture page that mimics Luma's
event page, so they keep passing when lu.ma is unreachable.
