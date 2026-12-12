# ui.py
"""
Premium UI/UX Layer for Netflix Checker Bot.
Strict adherence to modern Telegram Bot UI guidelines.
"""

import html as html_mod
import time
import threading

PARSE_HTML = "HTML"

# ═════════════════════════════════════════════════════════════
# SECTION 1: CORE FORMATTING UTILITIES
# ═════════════════════════════════════════════════════════════

def escape(text):
    if text is None:
        return ""
    return html_mod.escape(str(text), quote=False)

def bold(text):
    return f"<b>{escape(text)}</b>"

def code(text):
    return f"<code>{escape(text)}</code>"

def italic(text):
    return f"<i>{escape(text)}</i>"

def underline(text):
    return f"<u>{escape(text)}</u>"

def strikethrough(text):
    return f"<s>{escape(text)}</s>"

def spoiler(text):
    return f"<tg-spoiler>{escape(text)}</tg-spoiler>"

def quote(text):
    return f"<blockquote>{text}</blockquote>"

def expandable_quote(text):
    return f"<blockquote expandable>{text}</blockquote>"

def link(label, url):
    if not url:
        return escape(label)
    return f'<a href="{html_mod.escape(str(url), quote=True)}">{escape(label)}</a>'

def mention(label, user_id):
    return f'<a href="tg://user?id={user_id}">{escape(label)}</a>'

def _safe_show(bot_edit_func, text):
    try:
        bot_edit_func(text)
    except Exception:
        pass

# ═════════════════════════════════════════════════════════════
# SECTION 2: LAYOUT COMPONENTS
# ═════════════════════════════════════════════════════════════

def card(title, body_lines, footer=None):
    lines = [
        f"✦ {bold(title)}",
        "━━━━━━━━━━━━━━━━━━━━━━",
        ""
    ]
    lines.extend(body_lines)
    if footer:
        lines.extend(["", "━━━━━━━━━━━━━━━━━━━━━━", italic(footer)])
    return "\n".join(lines)

def success_card(title, body_lines, footer=None):
    return card(f"✅ {title}", body_lines, footer)

def error_card(title, body_lines, footer=None):
    return card(f"❌ {title}", body_lines, footer)

def warning_card(title, body_lines, footer=None):
    return card(f"⚠️ {title}", body_lines, footer)

def info_card(title, body_lines, footer=None):
    return card(f"✨ {title}", body_lines, footer)

def section(icon, title, content_lines):
    lines = [f"{icon} {bold(title)}"]
    lines.extend(content_lines)
    return "\n".join(lines)

# ═════════════════════════════════════════════════════════════
# SECTION 3: PROGRESS BARS & VISUALS
# ═════════════════════════════════════════════════════════════

def progress_bar(pct, length=12):
    pct = max(0, min(100, int(pct)))
    filled = int(round(length * pct / 100.0))
    empty = length - filled
    
    if pct == 100:
        bar = "🟩" * length
    elif pct > 0:
        bar = "🟨" * filled + "⬜" * empty
    else:
        bar = "⬜" * length
        
    return f"{code(bar)} {bold(f'{pct}%')}"

def animated_loading_bar(tg_edit_func, base_text_builder, duration_steps=5):
    """
    Animates a loading bar in the background.
    Returns a threading.Event that you can .set() to immediately stop the animation.
    """
    stop_event = threading.Event()
    
    def _animate():
        for i in range(1, duration_steps + 1):
            if stop_event.is_set():
                break
            pct = int((i / duration_steps) * 90)  # Cap at 90%
            # Wait in small chunks so it stops instantly when cancelled
            for _ in range(12):
                if stop_event.is_set():
                    break
                time.sleep(0.1)
            if stop_event.is_set():
                break
            _safe_show(tg_edit_func, base_text_builder(pct))
            
    t = threading.Thread(target=_animate, daemon=True)
    t.start()
    return stop_event

# ═════════════════════════════════════════════════════════════
# SECTION 4: START & DASHBOARD
# ═════════════════════════════════════════════════════════════

def start_menu(bal_s, is_admin):
    body = [
        f"👋 {bold('Welcome back!')}",
        "",
        f"💳 {bold('Balance:')} {code(bal_s)}",
        "",
        quote("Select an option below to begin.\n"
              "• 1 credit = 1 cookie check.\n"
              "• Use Bulk Check for multiple files."),
        "",
        f"👉 {bold('How to use:')}",
        "1. Tap an option below.",
        "2. Send your cookie text or .zip file.",
        "3. Wait for the automated report."
    ]
    if is_admin:
        body.extend([
            "",
            f"🛡 {bold('Admin Access Active')}",
            f"· {code('/forcecancel <id>')} to manage bulks."
        ])
    return card("Netflix Checker Dashboard", body, footer="System Online · Secure")

def mode_armed(mode_name, bal_s):
    body = [
        f"Mode: {bold(mode_name)}",
        f"Credits: {code(bal_s)}",
        "",
        quote(f"Send your cookie text, .txt, or .zip files directly in this chat.\n"
              f"The bot is now armed for {mode_name} mode.")
    ]
    return info_card(f"{mode_name} Mode Active", body)

def system_status(mode, bal_s, proxies, running, max_bulks, queue_len):
    body = [
        f"⚙️ {bold('System Overview')}",
        "",
        quote(f"· Mode       {code(mode or 'idle')}\n"
              f"· Credits    {code(bal_s)}\n"
              f"· Proxies    {code(str(proxies))}\n"
              f"· Bulk Jobs  {code(f'{running}/{max_bulks}')}\n"
              f"· Queue      {code(str(queue_len))}")
    ]
    return card("Status", body)

def user_credits(bal_s):
    body = [
        f"💳 {bold('Your Balance')}",
        "",
        quote(f"Available Credits: {code(bal_s)}")
    ]
    return info_card("Credits", body)

# ═════════════════════════════════════════════════════════════
# SECTION 5: SINGLE CHECK RESULTS
# ═════════════════════════════════════════════════════════════

def single_check_result(res):
    token = res.get("token") or ""
    pc = res.get("pc_link") or (("https://netflix.com/?nftoken=" + token) if token else "")
    mobile = res.get("mobile_link") or (("https://netflix.com/unsupported?nftoken=" + token) if token else "")
    ios = res.get("tv_link") or (("https://netflix.com/tv2?nftoken=" + token) if token else "")
    
    def yn(v):
        if v is True: return "✅ Yes"
        if v is False: return "❌ No"
        if v is None: return "—"
        return str(v)

    link_block = []
    if token:
        link_block.append(f"🖥 {link('PC Login', pc)}")
        link_block.append(f"📱 {link('Mobile Login', mobile)}")
        link_block.append(f"📺 {link('TV Login', ios)}")
        note = res.get("mint_error")
        if note:
            link_block.append(f"\n⚠️ {italic(escape(note)[:120])}")
    else:
        err = res.get("mint_error") or "no token"
        link_block.append(f"❌ Links unavailable: {code(escape(err)[:120])}")

    status_block = [
        f"📋 Plan      : {code(res.get('plan') or 'Unknown')}",
        f"👥 Streams   : {code(str(res.get('max_streams') if res.get('max_streams') is not None else '—'))}",
        f"📺 Quality   : {code(res.get('video_quality') or 'Unknown')}",
        f"🛡 Household : {yn(res.get('household_active'))}",
        f"▶ Playback  : {yn(res.get('playback_allowed'))}",
        f"📅 Member    : {code(res.get('member_since') or '—')}"
    ]

    profile_block = [
        f"👤 Name      : {code(res.get('name') or '—')}",
        f"📧 Email     : {code(res.get('email') or '—')}",
        f"🌍 Country   : {code(res.get('country') or '—')}",
        f"🔐 Password  : {code(res.get('password_status') or '—')}"
    ]

    _slots = res.get("extra_member_slots")
    _slots_src = res.get("extra_member_slots_source")
    _slots_disp = str(_slots) if _slots is not None else "—"
    if _slots_src == "unknown" or _slots in (None, "Unknown"):
        _slots_disp = "Unknown"

    extras_block = [
        f"➕ Extra Slots : {code(_slots_disp)}",
        f"🎭 Profiles    : {code(str(res.get('profiles') if res.get('profiles') is not None else '—'))}",
        f"📣 Ads Plan    : {yn(res.get('ads_plan'))}",
        f"🎁 Free Trial  : {yn(res.get('free_trial'))}"
    ]

    body = [
        section("🔗", "LOGIN LINKS", [quote("\n".join(link_block))]),
        "",
        section("📊", "ACCOUNT STATUS", [quote("\n".join(status_block))]),
        "",
        section("👤", "PROFILE DETAILS", [quote("\n".join(profile_block))]),
        "",
        section("✨", "ADD-ONS & FEATURES", [quote("\n".join(extras_block))])
    ]

    footer = "Checked by @netflix_checker_token_bot"
    if res.get("credits_remaining") is not None:
        footer += f" · Credits: {res.get('credits_remaining')}"

    return success_card("Cookie is Valid", body, footer=footer)

def single_check_loading(bal_s, pct=0):
    body = [
        progress_bar(pct, 12),
        "",
        f"⏳ {bold('Processing...')}",
        "",
        quote("Validating cookie, checking account status, and minting NFTokens. Please hold."),
        "",
        f"💳 Credits left: {code(bal_s)}"
    ]
    return card("Live Check", body)

# ═════════════════════════════════════════════════════════════
# SECTION 6: BULK PROCESSING & PROGRESS
# ═════════════════════════════════════════════════════════════

def bulk_queued(pos, cookies, source):
    body = [
        f"Position: {code(str(pos))}",
        f"Cookies: {code(str(cookies))}",
        f"File: {code(source)}",
        "",
        quote("Another bulk is running. This job will start automatically when a slot opens.")
    ]
    return info_card("Bulk Queued", body)

def bulk_started(job_id, cookies, source):
    body = [
        f"Job: {code(job_id)}",
        f"Cookies: {code(str(cookies))}",
        f"File: {code(source)}",
        "",
        quote("Send more files anytime — they will queue and run one after another.")
    ]
    return info_card("Bulk Started", body)

def bulk_progress(job_id, source, done, total, working, expired, errors, elapsed, cancelled=False, final=False, thread_error=None):
    total = max(int(total or 0), 1)
    done = max(0, min(int(done or 0), total))
    pct = int(100.0 * done / total)
    
    state = "DONE" if final and not cancelled else ("CANCELLED" if cancelled else "LIVE")
    
    stats_block = [
        f"✅ Working : {code(str(working))}",
        f"⌛ Expired : {code(str(expired))}",
        f"⚡ Errors  : {code(str(errors))}",
        f"⏱ Time    : {code(f'{elapsed:.1f}s')}"
    ]
    
    body = [
        progress_bar(pct, 14),
        "",
        f"📌 Status   · {bold(state)}",
        f"📦 Progress · {code(str(done))} / {code(str(total))}",
        "",
        quote("\n".join(stats_block)),
        "",
        f"🆔 {code(job_id)}",
        f"📥 {code(source[:40])}"
    ]
    if thread_error:
        body.extend(["", f"⚠️ {code(str(thread_error)[:200])}"])
        
    title = "Bulk Finished" if final else ("Bulk Cancelled" if cancelled else "Bulk Running")
    return card(title, body)

def job_cancelled_no_working(job_id, last_done, total, expired, errors, taken):
    pct = int(100.0 * last_done / max(total, 1))
    body = [
        f"Job: {code(job_id)}",
        f"Progress: {code(f'{last_done}/{total} ({pct}%)')}",
        f"Expired: {code(str(expired))}",
        f"Error: {code(str(errors))}",
        f"Time: {code(f'{taken:.2f}s')}"
    ]
    return warning_card("Bulk Cancelled — No Working Cookies", body)

def bulk_cancel_summary(job_id, last_done, total, working, expired, errors, taken):
    pct = int(100.0 * last_done / max(total, 1))
    body = [
        f"Job: {code(job_id)}",
        f"Progress: {code(f'{last_done}/{total} ({pct}%)')}",
        f"Valid: {code(str(working))}",
        f"Expired: {code(str(expired))}",
        f"Error: {code(str(errors))}",
        f"Time: {code(f'{taken:.2f}s')}",
        "",
        italic("Partial report of working cookies is attached if any were found.")
    ]
    return warning_card("Bulk Cancelled", body)

def bulk_empty(job_id, taken):
    body = [
        f"Job: {code(job_id)}",
        f"Working cookies: {code('0')}",
        f"Time: {code(f'{taken:.2f}s')}"
    ]
    return warning_card("Bulk Finished", body)

def out_of_credits(job_id, idx, total):
    body = [
        f"Job: {code(job_id)}",
        f"Stopped at: {code(f'{idx-1}/{total}')}",
        f"Balance: {code('0')}",
        "",
        italic("Remaining cookies were skipped.")
    ]
    return warning_card("Out of Credits", body)

def job_cancel_requested(job_id):
    body = [
        f"Job: {code(job_id)}",
        "",
        quote("Stopping after the current cookie finishes.")
    ]
    return warning_card("Cancel Requested", body)

def queue_started_notification(job_id, cookies, source):
    body = [
        f"Job: {code(job_id)}",
        f"Cookies: {code(str(cookies))}",
        f"File: {code(source[:40])}"
    ]
    return info_card("Queued Bulk Starting", body)

# ═════════════════════════════════════════════════════════════
# SECTION 7: CREDIT MANAGEMENT & ADMIN ACTIONS
# ═════════════════════════════════════════════════════════════

def admin_grant_success(target, amount, new_bal):
    body = [
        f"User: {code(str(target))}",
        f"Added: {code(str(amount))}",
        f"New Balance: {code(str(new_bal))}"
    ]
    return success_card("Credits Granted", body)

def credits_received(amount, new_bal):
    body = [
        f"Added: {code(str(amount))}",
        f"Balance: {code(str(new_bal))}"
    ]
    return success_card("Credits Received", body)

def force_cancel_summary(target, running, removed):
    body = [f"User ID: {code(str(target))}"]
    if running:
        body.append(f"Marked {code(str(running))} running job(s) to stop.")
    if removed:
        body.append(f"Removed {code(str(removed))} queued job(s).")
    body.append("")
    body.append("User notified.")
    return success_card("Force Cancel", body)

def no_bulk_found(target):
    body = [
        f"User ID: {code(str(target))}",
        "",
        "Nothing running or queued."
    ]
    return info_card("No Bulk Found", body)

# ═════════════════════════════════════════════════════════════
# SECTION 8: LIVE BOARD (Admin Dashboard)
# ═════════════════════════════════════════════════════════════

def live_board_header():
    return "✦ " + bold("Live Bulk Board") + "\n━━━━━━━━━━━━━━━━━━━━━━\n\n"

def live_board_running(jobs_data):
    if not jobs_data:
        return bold("RUNNING") + " · none\n"
    
    lines = [bold(f"RUNNING · {len(jobs_data)}")]
    for job in jobs_data:
        lines.append(f"· {code(job['id'])} user {code(job['uid'])} · {code(job['done'])}/{code(job['total'])} · {code(job['elapsed'])}{job['flag']}")
        if job.get('src'):
            lines.append(f"  file {code(job['src'])}")
    lines.append("")
    return "\n".join(lines)

def live_board_queue(queue_data):
    if not queue_data:
        return bold("QUEUE") + " · empty\n"
    
    lines = [bold(f"QUEUE · {len(queue_data)}")]
    for i, item in enumerate(queue_data, 1):
        lines.append(f"#{i}. user {code(item['uid'])} · chat {code(item['chat'])} · cookies {code(item['count'])} · {code(item['src'])}")
    lines.append("")
    return "\n".join(lines)

def live_board_footer():
    return "Force cancel · " + code("/forcecancel <user_id>") + "\n" + italic("Target user is notified. Partial reports still ship.")

# ═════════════════════════════════════════════════════════════
# SECTION 9: ERROR & WARNING HANDLING
# ═════════════════════════════════════════════════════════════

def cancel_nothing():
    return info_card("Nothing to Cancel", ["No bulk jobs are currently running or queued."])

def cancel_received(running, queued):
    body = []
    if running:
        body.append(f"Stopping {code(str(running))} running job(s) gracefully.")
    if queued:
        body.append(f"Removed {code(str(queued))} queued job(s).")
    if running:
        body.append("")
        body.append(quote("Partial reports will be sent for any completed cookies."))
    return success_card("Cancel Requested", body)

def single_parse_failed():
    body = [
        "Could not read cookies from that text.",
        "",
        italic("Credit refunded.")
    ]
    return error_card("Parse Failed", body)

def not_enough_credits(need, bal):
    body = [
        f"Need: {code(str(need))}",
        f"Balance: {code(str(bal))}",
        "",
        f"Ask an admin to grant credits using {code('/grant')}."
    ]
    return error_card("Not Enough Credits", body)

def bulk_not_enough_credits(need, bal):
    body = [
        f"Cookies: {code(str(need))}",
        f"Need: {code(str(need))}",
        f"Balance: {code(str(bal))}",
        "",
        f"Ask an admin to grant credits using {code('/grant')}."
    ]
    return error_card("Not Enough Credits for Bulk", body)

def bulk_no_cookies():
    return error_card("No Cookies", ["Nothing to check in that payload."])

def download_failed(err):
    body = [f"Detail: {code(str(err)[:200])}"]
    return error_card("Download Failed", body)

def parse_error_generic():
    return error_card("Parse Failed", ["Could not parse cookies from the provided text."])

def zip_read_failed(err):
    body = [f"Detail: {code(str(err)[:200])}"]
    return error_card("Zip Read Failed", body)

def mode_required():
    return info_card("Mode Required", ["Tap Single Check or Bulk Check first, then send your file or text."])

def admin_only():
    return error_card("Admin Only", ["This command is restricted."])

def invalid_input(msg):
    return error_card("Invalid Input", [msg])

def usage_credits():
    return error_card("Usage", [code("/credits <user_id>")])
