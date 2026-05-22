"""Transfermarkt market value crawler."""
import io
import json
import logging
import random
import re
import sys
import time
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout


# ── Fix Unicode Windows ───────────────────────────────────────────────────────
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
# ── Paths & logging ───────────────────────────────────────────────────────────
RAW_DIR = Path("raw_data/transfermarkt")
RAW_DIR.mkdir(parents=True, exist_ok=True)
PROFILE_DIR  = Path("chromium_profile_tm")
COOKIES_FILE = RAW_DIR / "cookies.json"
OUTPUT_FILE  = RAW_DIR / "market_value_raw_v2_2025.csv"
LOG_FILE     = RAW_DIR / "crawler.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(str(LOG_FILE), encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)


# ── Config ────────────────────────────────────────────────────────────────────
BASE_URL = "https://www.transfermarkt.com"
PL_LIST_URL = (
    "https://www.transfermarkt.com/premier-league/startseite/wettbewerb/GB1"
    "/plus/?saison_id=2024"
)

CLUBS_URL = (
    "https://www.transfermarkt.com/premier-league/transfers/wettbewerb/GB1"
    "/plus/?saison_id=2024"
)

PAGE_TIMEOUT    = 60_000  
SELECTOR_TIMEOUT= 30_000
RETRY_MAX       = 3
DELAY_MIN       = 2.0      
DELAY_MAX       = 5.0

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

STEALTH_JS = """
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
Object.defineProperty(navigator, 'languages',  { get: () => ['en-US', 'en'] });
Object.defineProperty(navigator, 'plugins',    { get: () => [1, 2, 3, 4, 5] });
window.chrome = { runtime: {} };
"""


# ── Cookie helpers ────────────────────────────────────────────────────────────

def save_cookies(context):
    cookies = context.cookies()
    COOKIES_FILE.write_text(
        json.dumps(cookies, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    logger.info("Saved %d cookies -> %s", len(cookies), COOKIES_FILE)


def load_cookies(context):
    if not COOKIES_FILE.exists():
        logger.info("No saved cookies.")
        return
    cookies = json.loads(COOKIES_FILE.read_text(encoding="utf-8"))
    context.add_cookies(cookies)
    logger.info("Loaded %d cookies.", len(cookies))


# ── Random delay ──────────────────────────────────────────────────────────────

def sleep():
    t = random.uniform(DELAY_MIN, DELAY_MAX)
    logger.info("  Sleep %.1fs...", t)
    time.sleep(t)


# ── Cloudflare waiter ─────────────────────────────────────────────────────────

def wait_cloudflare(page, timeout=120) -> bool:
    deadline = time.time() + timeout
    warned   = False
    while time.time() < deadline:
        try:
            title = page.title().lower()
        except Exception:
            time.sleep(2)
            continue
        if not any(k in title for k in
                   ["just a moment", "security", "verifying", "attention"]):
            logger.info("Cloudflare cleared.")
            return True
        if not warned:
            logger.warning("=" * 50)
            logger.warning("CLOUDFLARE DETECTED — window is open.")
            logger.warning("If checkbox appears: click it manually.")
            logger.warning("Auto-timeout in %ds.", timeout)
            logger.warning("=" * 50)
            warned = True
        time.sleep(2)
    logger.error("Cloudflare timeout.")
    return False


# ── Browser context ───────────────────────────────────────────────────────────

def make_context(p):
    """Launch persistent Chromium context (reuses session across calls)."""
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    ctx = p.chromium.launch_persistent_context(
        user_data_dir = str(PROFILE_DIR),
        headless      = False,
        slow_mo       = 120,
        args=[
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--no-first-run",
            "--no-default-browser-check",
            "--window-size=1400,900",
        ],
        viewport     = {"width": 1400, "height": 900},
        user_agent   = USER_AGENT,
        locale       = "en-US",
        timezone_id  = "Asia/Ho_Chi_Minh",
        extra_http_headers={
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": (
                "text/html,application/xhtml+xml,application/xml;"
                "q=0.9,image/avif,image/webp,*/*;q=0.8"
            ),
            "Referer": "https://www.google.com/",
        },
    )
    ctx.add_init_script(STEALTH_JS)
    load_cookies(ctx)
    return ctx


# ── Fetch page HTML ───────────────────────────────────────────────────────────

def fetch_page(page, url: str, wait_selector: str = None) -> str | None:
    """Navigate to URL, handle Cloudflare, return HTML or None."""
    for attempt in range(1, RETRY_MAX + 1):
        try:
            logger.info("  GET %s  (attempt %d)", url, attempt)
            page.goto(url, timeout=PAGE_TIMEOUT, wait_until="domcontentloaded")

            if not wait_cloudflare(page):
                logger.error("  Blocked by Cloudflare.")
                return None

            if wait_selector:
                try:
                    page.wait_for_selector(wait_selector, timeout=SELECTOR_TIMEOUT)
                except PWTimeout:
                    logger.warning("  Selector '%s' not found.", wait_selector)

            sleep()
            # Scroll de trigger lazy load
            for _ in range(2):
                page.mouse.wheel(0, 600)
                time.sleep(0.8)

            return page.content()

        except Exception as exc:
            logger.warning("  Attempt %d failed: %s", attempt, exc)
            time.sleep(DELAY_MAX * attempt)

    return None



def get_club_urls(html: str) -> list[str]:
    """Extract all club page URLs from PL overview page."""
    soup  = BeautifulSoup(html, "lxml")
    links = soup.select("table.items tbody tr td.hauptlink a[href*='/startseite/verein/']")
    urls  = []
    seen  = set()
    for a in links:
        href = a.get("href", "")
        if href and href not in seen:
            seen.add(href)
            # Them show=all de lay het cau thu
            url = BASE_URL + href.split("?")[0] + "/plus/1"
            urls.append(url)
    logger.info("Found %d club URLs.", len(urls))
    return urls


# ── Parse: danh sach cau thu trong 1 CLB ─────────────────────────────────────

def parse_squad_page(html: str, club_name: str) -> list[dict]:
    """Parse player list from a club squad page."""
    soup    = BeautifulSoup(html, "lxml")
    players = []

    rows = soup.select("table.items tbody tr.odd, table.items tbody tr.even")
    if not rows:
        logger.warning("  No player rows found for %s.", club_name)
        return players

    for row in rows:
        try:
            # Player name + URL
            name_tag = row.select_one("td.hauptlink a")
            if not name_tag:
                continue
            player_name = name_tag.get_text(strip=True)
            player_url  = BASE_URL + name_tag.get("href", "")

            # Position
            pos_tag  = row.select_one("td:nth-child(2) table tr:nth-child(2) td")
            position = pos_tag.get_text(strip=True) if pos_tag else ""

            # Age + DOB
            age_tag = row.select_one("td.zentriert:nth-child(3)")
            age     = age_tag.get_text(strip=True) if age_tag else ""

            # Nationality (co the nhieu)
            nat_imgs     = row.select("td.zentriert img.flaggenrahmen")
            nationalities= ", ".join(
                img.get("title", img.get("alt", "")) for img in nat_imgs
            )

            # Market value
            mv_tag       = row.select_one("td.rechts.hauptlink")
            market_value = mv_tag.get_text(strip=True) if mv_tag else ""

            players.append({
                "player_name"  : player_name,
                "current_club" : club_name,
                "position"     : position,
                "age"          : age,
                "nationality"  : nationalities,
                "market_value" : market_value,
                "player_url"   : player_url,
            })
        except Exception as exc:
            logger.debug("  Row parse error: %s", exc)

    logger.info("  Parsed %d players for %s.", len(players), club_name)
    return players


# ── Parse: trang ca nhan cau thu ─────────────────────────────────────────────

def parse_player_page(html: str, base: dict) -> dict:
    """Enrich player dict with detailed info from their profile page."""
    soup   = BeautifulSoup(html, "lxml")
    record = base.copy()

    # ── Info table: dùng đúng structure của Transfermarkt ─────────────────────
    # Structure thực tế:
    # <li class="data-header__label">
    #     Date of birth: <span class="data-header__content">...</span>
    # </li>
    # HOẶC dạng info-table__content với label/value xen kẽ

    info = {}

    # Cách 1: parse từ data-header__items (DOB, height, nationality, foot...)
    header_items = soup.select("div.data-header__details ul li")
    for li in header_items:
        full_text = li.get_text(" ", strip=True)
        # Mỗi li chứa label + value, ví dụ: "Date of birth: Jan 1, 2000 (24)"
        span = li.select_one("span.data-header__content, a")
        label_node = li.find(string=True, recursive=False)
        if label_node and span:
            key = label_node.strip().rstrip(":").lower()
            info[key] = span.get_text(strip=True)

    # Cách 2: parse từ info-table (contract, joined, previous club, foot...)
    # Structure: <span class="info-table__content--bold">Label:</span>
    #            <span class="info-table__content">Value</span>
    info_table = soup.select("div.info-table__content-wrapper, div[class*='info-table']")
    
    # Lấy tất cả span trong info-table theo cặp label-value
    all_spans = soup.select("span.info-table__content")
    i = 0
    while i < len(all_spans) - 1:
        span = all_spans[i]
        if "info-table__content--bold" in span.get("class", []):
            key = span.get_text(strip=True).rstrip(":").lower()
            val_span = all_spans[i + 1]
            if "info-table__content--bold" not in val_span.get("class", []):
                info[key] = val_span.get_text(strip=True)
                i += 2
                continue
        i += 1

    logger.debug("  Info keys found: %s", list(info.keys()))

    # ── Map vào các trường cần thiết ──────────────────────────────────────────
    # Date of birth: "Mar 5, 2001 (23)" -> tách phần ngày
    dob_raw = info.get("date of birth", "")
    if dob_raw:
        # Bỏ phần tuổi trong ngoặc "(23)"
        record["date_of_birth"] = re.sub(r"\s*\(\d+\)", "", dob_raw).strip()
    else:
        record["date_of_birth"] = ""

    record["height"]         = info.get("height", "")
    record["preferred_foot"] = info.get("foot", "")
    record["joined_club"]    = info.get("joined", "")
    record["contract_until"] = (
        info.get("contract expires", "")
        or info.get("contract until", "")
        or info.get("contract", "")
    )
    record["previous_club"]  = (
        info.get("previous club", "")
        or info.get("former club", "")
    )

    # ── Market value hiện tại ─────────────────────────────────────────────────
    mv_current = soup.select_one(
        "div.tm-player-market-value-development__current-value"
    )
    if mv_current:
        record["market_value"] = mv_current.get_text(strip=True)

    record["market_value_eur"] = parse_market_value_eur(
        record.get("market_value", "")
    )

    # ── Highest market value ──────────────────────────────────────────────────
    # Structure: <div class="...max-value">€180.00m</div>
    # Nhưng thường nằm trong wrapper có thêm text "highest market value"
    mv_max_wrap = soup.select_one(
        "div.tm-player-market-value-development__max"
    )
    if mv_max_wrap:
        # Lấy value (thường là thẻ con đầu tiên hoặc text trực tiếp)
        mv_max_val = mv_max_wrap.select_one(
            "div.tm-player-market-value-development__max-value"
        )
        if mv_max_val:
            record["highest_market_value"] = mv_max_val.get_text(strip=True)
        else:
            record["highest_market_value"] = mv_max_wrap.get_text(strip=True)
    else:
        # Fallback: tìm theo text pattern
        all_divs = soup.find_all(
            "div",
            class_=lambda c: c and "max-value" in c
        )
        record["highest_market_value"] = (
            all_divs[0].get_text(strip=True) if all_divs else ""
        )

    # ── Nationality fallback ──────────────────────────────────────────────────
    if not record.get("nationality"):
        nat_imgs = soup.select(
            "div.data-header__items span.data-header__label img, "
            "div.data-header__details img.flaggenrahmen"
        )
        record["nationality"] = ", ".join(
            img.get("title", img.get("alt", ""))
            for img in nat_imgs if img.get("title") or img.get("alt")
        )

    return record


# ── Utility: parse market value -> EUR float ──────────────────────────────────

def parse_market_value_eur(raw: str) -> float | str:
    """Convert '€45.00m' / '€500k' -> float EUR."""
    raw = raw.strip().replace(",", ".")
    m   = re.search(r"[\d.]+", raw)
    if not m:
        return ""
    num = float(m.group())
    if "bn" in raw.lower():
        num *= 1_000_000_000
    elif "m" in raw.lower():
        num *= 1_000_000
    elif "k" in raw.lower():
        num *= 1_000
    return num


# ── Get club name from HTML ───────────────────────────────────────────────────

def get_club_name(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    h1   = soup.select_one("h1.data-header__headline-wrapper")
    return h1.get_text(strip=True) if h1 else "Unknown"


# ── Main pipeline ─────────────────────────────────────────────────────────────

def crawl():
    logger.info("=" * 60)
    logger.info("TRANSFERMARKT PREMIER LEAGUE CRAWLER")
    logger.info("=" * 60)

    all_players: list[dict] = []

    with sync_playwright() as p:
        ctx  = make_context(p)
        page = ctx.new_page()

        # Block anh/font/media de nhanh hon
        def block(route):
            if route.request.resource_type in ("image", "font", "media", "stylesheet"):
                route.abort()
            else:
                route.continue_()
        page.route("**/*", block)

        # ── 1. Mo trang PL overview de lay danh sach CLB ─────────────────────
        logger.info("Step 1: Fetch PL overview page...")
        html = fetch_page(page, PL_LIST_URL, "table.items")

        club_urls = []
        if html:
            club_urls = get_club_urls(html)
            save_cookies(ctx)

        if not club_urls:
            logger.error(
                "Could not get club list. "
                "Try opening %s manually, then re-run.", PL_LIST_URL
            )
            ctx.close()
            return

        logger.info("Total clubs: %d", len(club_urls))

        # ── 2. Vao tung trang CLB ─────────────────────────────────────────────
        for club_idx, club_url in enumerate(club_urls, 1):
            logger.info("-" * 50)
            logger.info("Club %d/%d: %s", club_idx, len(club_urls), club_url)

            html = fetch_page(page, club_url, "table.items")
            if not html:
                logger.warning("  Skipping club (fetch failed).")
                continue

            club_name   = get_club_name(html)
            squad_list  = parse_squad_page(html, club_name)

            if not squad_list:
                logger.warning("  Empty squad, skipping.")
                continue

            # ── 3. Vao tung trang cau thu ─────────────────────────────────────
            for p_idx, player_base in enumerate(squad_list, 1):
                purl = player_base.get("player_url", "")
                logger.info(
                    "  Player %d/%d: %s",
                    p_idx, len(squad_list), player_base["player_name"]
                )

                if not purl or purl == BASE_URL:
                    all_players.append(player_base)
                    continue

                p_html = fetch_page(page, purl)
                if p_html:
                    enriched = parse_player_page(p_html, player_base)
                    all_players.append(enriched)
                else:
                    logger.warning("    Fetch failed, using squad-page data only.")
                    player_base["market_value_eur"] = parse_market_value_eur(
                        player_base.get("market_value", "")
                    )
                    all_players.append(player_base)

                # Luu tam moi 20 cau thu de khoi mat data
                if len(all_players) % 20 == 0:
                    _save_checkpoint(all_players)

            save_cookies(ctx)

        ctx.close()

    # ── 4. Export CSV ─────────────────────────────────────────────────────────
    if not all_players:
        logger.error("No data collected.")
        return

    _save_final(all_players)


def _save_checkpoint(players: list[dict]):
    df = pd.DataFrame(players)
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
    logger.info("  [Checkpoint] %d players saved.", len(players))


def _save_final(players: list[dict]):
    COLS_ORDER = [
        "player_name", "current_club", "position", "age", "nationality",
        "market_value", "market_value_eur", "highest_market_value",
        "contract_until", "date_of_birth", "height", "preferred_foot",
        "joined_club", "previous_club", "player_url",
    ]
    df = pd.DataFrame(players)

    # Sap xep cot theo thu tu mong muon (cot nao khong co thi bo qua)
    ordered = [c for c in COLS_ORDER if c in df.columns]
    extras  = [c for c in df.columns if c not in ordered]
    df      = df[ordered + extras]

    # Sap xep theo market value giam dan
    if "market_value_eur" in df.columns:
        df["market_value_eur"] = pd.to_numeric(df["market_value_eur"], errors="coerce")
        df = df.sort_values("market_value_eur", ascending=False)

    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
    logger.info("=" * 60)
    logger.info("DONE: %d players saved -> %s", len(df), OUTPUT_FILE.resolve())
    logger.info("=" * 60)

    # Preview
    print(f"\nPreview ({len(df)} players):")
    preview_cols = [c for c in
                    ["player_name", "current_club", "position", "age",
                     "market_value", "market_value_eur"]
                    if c in df.columns]
    print(df[preview_cols].head(10).to_string(index=False))


if __name__ == "__main__":
    crawl()