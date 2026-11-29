# ATEST03 Unit 3 — Mobile (Appium) and asynchronous systems (Days 9–12)

Guides: [Day 9](docs/unit3/Day9.md) · [Day 10](docs/unit3/Day10.md) · [Day 11](docs/unit3/Day11.md) ·
[Day 12](docs/unit3/Day12.md) — index: [docs/README.md](docs/README.md)

This repository holds the **shop-bdd** project as it stands after Unit 3: the web BDD framework
for Swag Labs, `www.saucedemo.com` (features, steps, web page objects) extended with the mobile app
(Appium, Day 11: `framework/adapters/mobile/`, `tests/mobile/`) and the asynchronous order-events
system (Day 12: `sandbox/`, `framework/events/`, `tests/events/`). Unit 4's additions (container
image, performance tests, cloud execution, CI/CD workflows) are in
[ATEST03-unit4](https://github.com/TrangTT4T/ATEST03-unit4).

Systems used: the demo shop Swag Labs `www.saucedemo.com` (web), Sauce Labs My Demo App
(Android), and a local order-events sandbox (`sandbox/`).

> **Moved to Swag Labs (2026-11-29).** The web part first tested the Shopify demo store
> `sauce-demo.myshopify.com`; its bot check ("Verify you are human", "Just a moment…") and rate
> limit kept stopping the browser tests, and a bot check is never bypassed. Swag Labs is a demo
> shop made for test automation. The requirement ids stayed (REQ-01…09), their content follows
> the new shop: sorting instead of search, login instead of sign-up, a full checkout with tax.

## ATEST03 course repositories

One repository per unit:

| Unit | Days | Topic | Repository |
| --- | --- | --- | --- |
| 1 | 1–4 | BDD automation design and framework practices (behave + Selenium) | [ATEST03-unit1](https://github.com/TrangTT4T/ATEST03-unit1) (Shopify), [unit1-lab](https://github.com/TrangTT4T/unit1-lab) (Swag Labs) |
| 2 | 5–8 | Playwright end-to-end automation (pytest + Playwright) | [ATEST03-unit2](https://github.com/TrangTT4T/ATEST03-unit2) |
| 3 | 9–12 | Mobile (Appium) and asynchronous systems | **ATEST03-unit3** (this repository) |
| 4 | 13–18 | Containers, AWS cloud execution, performance (JMeter), CI/CD | [ATEST03-unit4](https://github.com/TrangTT4T/ATEST03-unit4) |
| 5 | 19–22 | Mock project: Swag Labs, end to end, without AWS | [ATEST03-unit5-mock](https://github.com/TrangTT4T/ATEST03-unit5-mock) |

---

# shop-bdd — BDD automation for Swag Labs (www.saucedemo.com)

Executable specifications (Gherkin + pytest-bdd) for the demo shop Swag Labs, run either
in a real browser (Playwright) or fully offline against a recorded catalogue — plus the
mobile app (Appium, Unit 3 Day 11) and an asynchronous order-events system (Unit 3 Day 12).

## Quick start

Requires **Python 3.12**: the version in `.python-version` (PyCharm, VS Code, pyenv and uv pick it up), the same as CI and the Docker image of Units 3–5.

```bash
python -m venv .venv
```

```bash
source .venv/bin/activate        # Windows: .venv\Scripts\activate
```

```bash
pip install -r requirements-dev.txt
```

```bash
playwright install chromium
```

```bash
cp .env.example .env             # live web runs: fill in the demo accounts shown on www.saucedemo.com
```

The accounts live only in `.env` (git ignores it). Without it the live web tests are skipped with
the variables to set; offline runs (`--store fake`) make up their own accounts and need no `.env`.

| Goal | Command |
|---|---|
| Everything local, in parallel: unit tests, offline BDD, events sandbox | `pytest --store fake -n auto` |
| Asynchronous-system tests only (local sandbox) | `pytest --store fake tests/events tests/test_order_events.py` |
| The same against the fixed sandbox build (all must pass) | `... --sandbox-build fixed` |
| Smoke on the live store | `pytest tests/test_*.py -m smoke` |
| Page-object tests (live) | `pytest tests/pages` |
| End-to-end workflows, priority 1 (live) | `pytest tests/e2e -m p1` |
| All end-to-end workflows (live) | `pytest tests/e2e` |
| A workflow with a full trace | `pytest tests/e2e -m p1 --tracing on` then `playwright show-trace reports/artifacts/<test>/trace.zip` |
| Every live web test: BDD, page objects, end-to-end (about 35 s) | `pytest --store web -n 4 tests/test_*.py tests/pages tests/e2e` |
| One requirement | `pytest -m REQ-05` |
| Watch the browser | `pytest -m smoke --headed --slowmo 300` |
| Fail if a requirement has no scenario | `pytest --store fake --fail-on-uncovered` |
| Code coverage gate (≥ 90 % of offline-reachable code; see `[tool.coverage]`) | `pytest --store fake -n auto --cov` |
| Mobile: BDD `@mobile` scenarios + `tests/mobile` (needs Appium and a device) | `pytest --store mobile` |
| Quality gate (as CI) | `ruff check . && ruff format --check . && mypy && python -m framework.review --strict` |
| BDD review report (step usage, ambiguity, smells) | `python -m framework.review` → `reports/bdd-review.md` |
| Architecture fitness tests | `pytest tests/unit/test_architecture.py` |

Options also read environment variables: `SHOP_STORE=fake`, `SHOP_UI_TIMEOUT_MS=20000`,
`SHOP_SANDBOX_BUILD=fixed`, `SHOP_SANDBOX_URL=http://127.0.0.1:8765`.

## Architecture

```
features/*.feature            WHAT: business behaviour, tagged with requirement + risk
        │
tests/steps/*.py              GLUE: thin, typed steps; call the Store port only
        │
framework/ports.py            Store protocol  ◀── the only API steps may use
        │
        ├── framework/adapters/fake.py          in-memory, fed by tests/data/catalogue_snapshot.json
        ├── framework/adapters/mobile/          My Demo App (Appium), see below
        └── framework/adapters/web/             Swag Labs (Playwright)
              store.py        orchestration + cross-layer consistency check
              cart_storage.py the shop's data layer: the cart in localStorage (check + fast set-up)
              session.py      log in once per account, then reuse its session cookie
              guard.py        bot-check / outage detection
              diagnostics.py  console errors + failed shop requests, kept for failures
              shop.py         Shop facade: one entry point to every page object
              components/     header, side menu, product grid, cart rows
              pages/          page objects: the ONLY place with selectors and waits
        │
framework/domain.py           Money, Catalogue, Product, Cart, OrderSummary, SortOrder, ...: typed values
framework/accounts.py         logins by role: demo accounts from .env, wrong logins made up per call
framework/testdata.py         builders: new_customer(), unknown_login()
framework/plugins/            pytest plugins: fixtures, tag rules, evidence, traceability
requirements.toml             requirement registry: ids, titles, risk (single source of truth)
```

### Layer rules (checked in review)

1. Feature files contain no selectors, URLs, or clicks.
2. Steps call only `Store` methods and assert on domain objects. No Playwright imports.
3. Selectors and waits live only in `framework/adapters/web/pages/`.
4. Every wait waits for proof (a server response, a URL, a visible element). No `sleep`.
5. Money is `Money` (Decimal). Never float.
6. No price in a feature file: expected prices come from the catalogue (the recorded snapshot),
   so a page that shows a wrong price fails against it.
7. Logic in plugins lives in pure functions (`framework/requirements.py`,
   `framework/traceability.py`, `framework/review.py`) with unit tests; hooks only adapt.
8. Step patterns are built with `parsed(...)` and every quoted placeholder is typed
   `"{x:Quoted}"` (`framework/step_types.py`). A plain `"{x}"` also matches text containing
   quotes, which makes two definitions match one Gherkin line; pytest-bdd then picks one
   silently.

Rules 2, 3, and 4 are enforced by `tests/unit/test_architecture.py`; rule 8 and the Gherkin
rules by `python -m framework.review --strict`.

## Web shop: Swag Labs

| What | How the framework handles it |
|---|---|
| Every page needs a login | `Given a logged-in customer with an empty cart` logs in through the form **once per account and worker**, then puts the saved session cookie into each new browser context (`session.py`; renewed after 9 minutes, the cookie lasts 10). The login scenarios always use the form. |
| Accounts | `SWAG_USERNAME`, `SWAG_LOCKED_OUT_USERNAME`, `SWAG_PASSWORD` in `.env` (`.env.example` lists them); unknown users, wrong passwords and empty fields are made up per call (`framework/accounts.py`). Passwords never appear in a repr or a log line. |
| No product API | The expected catalogue is a recorded snapshot (`tests/data/catalogue_snapshot.json`: id, name, price, description). |
| The cart lives in the browser | `localStorage["cart-contents"]` holds product ids. Set-up writes it (fast, no clicks); every cart read compares the cart page with it and with the header badge (`CartInconsistencyError`). |
| One of each product | A product is in the cart or not: web quantities are always 1; `set_quantity` and quantities above 1 raise `NotSupportedOnPlatformError` (the mobile app has quantities). |
| Checkout | Information (a made-up customer) → overview (item total, 8 % tax, total) → Finish. The shop takes no payment, so the order is completed. |

## Page-object library (for plain Playwright tests)

`Shop` gives every page object; the `shop` fixture provides one per test, logged in as the
standard customer (fresh browser context, saved session), `visitor_shop` one that is not logged in:

```python
def test_the_list_matches_the_catalogue(shop: Shop) -> None:
    cards = shop.inventory().open().products()
    assert sorted(c.name for c in cards) == shop.catalogue.names()
```

| `shop.` | Page object | Main methods |
|---|---|---|
| `login()` | `LoginPage` | `open()`, `log_in(credentials)` → `LoginOutcome`, `error_text()` |
| `inventory()` | `InventoryPage` | `open()`, `visit()` (False when sent to log in), `products()`, `sort_by(order)`, `open_product(name)`, `grid.add(name)` |
| `open_product(name)` / `product()` | `ProductPage` | `read()`, `add_to_cart()`, `remove_from_cart()`, `back_to_products()` |
| `cart()` | `CartPage` | `open()`, `read()`, `is_empty()`, `remove(name)`, `continue_shopping()`, `check_out()` |
| `checkout_information()` | `CheckoutInformationPage` | `fill(customer)`, `continue_to_overview()` |
| `checkout_overview()` | `CheckoutOverviewPage` | `order_summary()` → `OrderSummary`, `finish()` |
| `checkout_complete()` | `CheckoutCompletePage` | `confirmation_text()`, `back_home()` |
| `storage` | `CartStorage` | `ids()`, `cart()`, `fill(names)` — the cart the shop stores; fast set-up |
| `start_session(credentials, sessions)` | — | logged in on the products page (saved session, else the form) |

Every page object also has `header` (title, cart badge, cart icon), `menu` (side menu: All Items,
About, Logout, Reset App State), `last_status` (HTTP status of the last `open`), and `page_title()`.

## End-to-end workflow tests (Unit 2)

`tests/e2e/` automates the prioritised workflows with plain Playwright tests:

| Priority | Workflow | File |
|---|---|---|
| P1 | Purchase journey: sort by price → product page → add three → cart → remove one → checkout summary → Finish | `test_purchase_journey.py` |
| P1 | The added product is what the shop stores (localStorage observed, nothing mocked) | `test_network_control.py` |
| P2 | Sort by name → product details; a visitor cannot skip the login; two shoppers' carts are separate | `test_find_and_protect.py` |
| P2 | Product images fail (HTTP 500 / broken network): details shown, product can still be added | `test_network_control.py` |
| P2 | The shop works with third-party telemetry (backtrace.io) silenced | `test_network_control.py` |

Building blocks:

- `business_step(page, "...")` (`framework/adapters/web/steps.py`): logs the step and groups
  its actions under that title in the Playwright trace.
- `silence_third_parties(context)` and `simulate_failure(page, url, status)`
  (`framework/adapters/web/network.py`). Every e2e test silences third parties automatically.
- `@covers("REQ-03", ...)` (`framework/requirements_marks.py`): e2e results count in the
  traceability matrix next to the BDD scenarios.

## Mobile (Unit 3): My Demo App on Android with Appium

The same Store port has a third adapter, `MobileStore` (`framework/adapters/mobile/`), built
from screen objects. `features/mobile_cart.feature` reuses the Unit 1 cart steps unchanged with
the app's products; `tests/mobile/` holds plain Appium workflow tests (checkout, login rules).

Prerequisites on your machine: Android Studio with an emulator (or a phone with USB debugging),
Node.js 22.22.2+ / 24.15+, Appium 4 and its UiAutomator2 driver, and the app's APK
(release 2.3.0 of `saucelabs/my-demo-app-android`).

```bash
npm install -g appium
```

```bash
appium driver install uiautomator2
```

```bash
appium
```

then, in a second terminal:

```bash
SHOP_ANDROID_APP=/path/to/my-demo-app.apk SHOP_ANDROID_AVD=Pixel_8 pytest --store mobile
```

| Option | Environment variable | Default |
|---|---|---|
| `--appium-url` | `SHOP_APPIUM_URL` | `http://127.0.0.1:4723` |
| `--android-app` | `SHOP_ANDROID_APP` | — (app already installed) |
| `--android-device` | `SHOP_ANDROID_DEVICE` | `Android Emulator` |
| `--android-avd` | `SHOP_ANDROID_AVD` | — (Appium starts this emulator) |

**Platform selection** — each run deselects what its platform cannot run (a summary line says how many and why):

| `--store` | BDD `@web` | BDD `@mobile` | `tests/e2e`, `tests/pages` | `tests/mobile` |
|---|---|---|---|---|
| `fake` | run (web catalogue) | run (app catalogue) | — | — |
| `web` | run | — | run | — |
| `mobile` | — | run | — | run |

**No device?** `pytest --store mobile` reports every mobile test **BLOCKED** with the reason
("no Appium server at …", or "mobile environment not ready: Neither ANDROID_HOME …"),
and tries to start the session only once.

**App data without a device.** `tests/data/mobile_catalogue.json` (24 products, USD) and
`tests/data/mobile_ui_inventory.json` (every id and content description per layout) were
extracted from the app's source with `tools/`; `tests/unit/test_mobile.py` checks every
locator against the inventory. Refresh after an app update:

```bash
git clone --depth 1 https://github.com/saucelabs/my-demo-app-android.git /tmp/mda
```

```bash
python -m tools.extract_mobile_catalogue /tmp/mda tests/data/mobile_catalogue.json
```

```bash
python -m tools.extract_ui_inventory /tmp/mda tests/data/mobile_ui_inventory.json
```

**Evidence on failure** (`reports/mobile/<test>/`): `screenshot.png`, `page_source.xml`,
`logcat.txt`, `device_info.json`, `capabilities.json` (secrets masked), `recording.mp4`.

**App behaviour noted from its source:** any non-empty password is accepted except for
`alice@example.com` (locked out) — recorded as a strict xfail; delivery adds $5.99 at review.

## Asynchronous systems (Unit 3): the order-events sandbox

`sandbox/` is a small order-fulfilment back end and the **system under test** of Day 12:
`POST /orders` answers `202 Accepted`; payment, packing and shipping happen later through an
in-memory broker with at-least-once delivery (acks, visibility timeout 0.6 s, retries with
backoff 0.2 s / 0.4 s, 3 attempts, dead-letter queue); a projector builds the read model and
pushes status frames over WebSocket (`/ws?correlation_id=…&since=…`). Faults are injected per
correlation id (`POST /admin/faults`): `duplicate`, `lose_ack`, `deliver_after`, `delay`,
`gateway_fail`, `gateway_slow`, `drop_connection`.

The tests treat it as a black box (an architecture test forbids importing it):
`framework/events` talks HTTP + WebSocket, and each test gets an `OrderFlow` with its own
correlation id that follows the live status **before** acting. Every pytest-xdist worker
starts its own sandbox on a free port. Run one by hand to explore it:

```bash
python -m sandbox --port 8765 --build release
```

| Where | What |
|---|---|
| `features/order_events.feature` | The business rules (REQ-10…13), same tag rules as every feature |
| `tests/events/` | Fault-injection tests: duplicates, lost acks, resubmits, timeouts, ordering, DLQ, redrive, reconnect, worker outage |
| `framework/events/findings.py` | Known defects D-12-01…03 and the builds they are in |
| `reports/events/evidence.md` | Execution evidence for every events test (Day 10 template), written each run |
| `reports/events/<test>/` | On failure or known defect: deliveries, events, frames, payments, DLQ, faults, log excerpt |

**Known defects in build `release`** (strict xfail, `raises=AssertionError`):

| Id | Severity | Finding | Requirement |
|---|---|---|---|
| D-12-01 | Critical | A payment retried after a gateway timeout charges the customer twice | REQ-10 |
| D-12-02 | High | A late "packed" update overwrites "shipped": the status goes backwards | REQ-11 |
| D-12-03 | Medium | After a reconnect, the live status skips one update | REQ-13 |

`--sandbox-build fixed` runs the same tests against the corrected build: all 20 must pass,
which proves that each defect test fails **only** because of its defect.

## Browser context defaults

Every browser context defaults to `locale="en-US"` and `timezone_id="America/New_York"`
(`browser_context_args` in `framework/plugins/fixtures.py`); override per test with
`@pytest.mark.browser_context_args(...)`. `new_shop()` creates extra isolated shoppers.

## Known shop defects and testability notes

| Finding | Evidence | Handled by |
|---|---|---|
| **F1** — after Reset App State the cart is empty, but the product's button still says "Remove" | `tests/pages/test_cart_pages.py::test_reset_app_state_resets_the_product_buttons` (`xfail(strict=True)`) | The cart itself is checked by passing tests (BDD and page level) |
| The address changes before the page is drawn: right after a click on a product name the product **list** is still shown under the product page's address | Strict-mode violation (six product names) | `ProductPage.wait_until_loaded` waits for the back button, which only the product page has |
| Checkout opens with an empty cart | Observed live | Not a registered requirement; the fake mirrors it |
| An unknown address answers HTTP 404 with an empty page | Observed live | `open_missing_page` checks the status |

A strict `xfail` turns a known defect into a tripwire: when the shop fixes it,
the test passes unexpectedly, fails the run, and tells you to remove the marker.

## Tags and the requirement registry

Every scenario needs:

| Tag | Rule |
|---|---|
| `@REQ-xx` | ≥ 1, each listed in `requirements.toml` |
| `@risk-high/medium/low` | exactly 1, equal to the highest risk of its requirements |
| `@smoke` / `@regression` | exactly 1 |
| `@web` / `@api` / `@mobile` | ≥ 1 (usually on the `Feature`) |
| `@manual` | optional; then risk and suite tags are not required, and the scenario is skipped |

Broken rules stop the run at collection time with a list of every problem.

To add a requirement: add it to `requirements.toml`, then write scenarios.
`--fail-on-uncovered` (on in CI) fails the run while it has none.

## Outcome classes

| Outcome | Raised by | Meaning |
|---|---|---|
| **FAIL** | `AssertionError`, `CartInconsistencyError` | Product defect |
| **KNOWN DEFECT** | strict xfail (a registered defect) | Requirement not met, documented; turns FAIL if the defect disappears unannounced |
| **BLOCKED** | `EnvironmentBlockedError` | Bot protection / outage. Not a defect: rerun later, with less load |
| **MANUAL** | `@manual` | Known, documented automation gap |
| **NOT COVERED** | — | Registered requirement without any scenario |
| **NOT RUN** | — | Has scenarios, but none selected in this run |

The traceability matrix is printed after every run and written to
`reports/traceability.csv` and `reports/traceability.md`.

## Evidence on failure

| Where | What |
|---|---|
| Terminal "Captured log" | Every scenario and step, plus what the store adapter did |
| `reports/evidence/<test>/<step>.png` | Full-page screenshot at the failing **business step** |
| `reports/evidence/<test>/<step>.json` | Step, error, URL, browser console errors, failed shop requests |
| `reports/artifacts/<test>/trace.zip` | Playwright trace: `playwright show-trace <file>` |

## Working with a live third-party site

- Swag Labs is made for test automation: `-n 4` is fine. Keep the load reasonable all the same.
- Set-up goes through the shop's data layer (session cookie, localStorage); checks go through the UI.
- Each scenario gets a new browser context (and so a new, empty cart) with no clean-up requests.
- Never try to bypass bot protection. A BLOCKED run is information, not a failure to hide.

## CI

Continuous integration, the container image and cloud runs are Unit 4 topics: see
[ATEST03-unit4](https://github.com/TrangTT4T/ATEST03-unit4). Here, run the same gates locally:
`ruff check . && ruff format --check . && mypy && python -m framework.review --strict` and
`pytest --store fake -n auto --fail-on-uncovered --cov`.

## Refreshing the offline catalogue

`tests/data/catalogue_snapshot.json` records the six Swag Labs products (id from
`inventory-item.html?id=…`, name, price, description) as the standard demo account sees them.
If the shop changes, re-record it and run `pytest tests/unit` — the snapshot tests
state the shop facts the scenarios rely on.
