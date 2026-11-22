"""Opportunity Lab, part 4: read replies from the inbox so the Closer knows who answered.

.env:  INBOX_IMAP_HOST=imap.gmail.com   INBOX_USER=you@yourdomain.com   INBOX_PASS=<app password>
Google Workspace / Gmail: turn on 2-step verification, then create an App password (myaccount.google.com/apppasswords).
Microsoft 365 no longer allows password IMAP; use a Google Workspace mailbox for the agents, or forward replies to one."""
import email
import imaplib
import importlib.util
import os
import re
import sys
from email.header import decode_header, make_header
from email.utils import parseaddr


def _load(name):
    key = f"office_plugin_opportunity_lab_{name}"
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, __file__.replace("inbox.py", f"{name}.py"))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


STOP = re.compile(r"\b(stop|unsubscribe|remove me|do not (?:contact|email)|not interested|no thanks)\b", re.I)
YES = re.compile(r"\b(interested|pilot|demo|call|meeting|trial|sign (?:us|me) up|let'?s talk|how much|pricing|send (?:me )?(?:more|details))\b", re.I)
AUTO = re.compile(r"\b(out of (?:the )?office|automatic reply|auto-?reply|on leave|undeliverable|delivery status notification)\b", re.I)


def _body(msg):
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain" and "attachment" not in str(part.get("Content-Disposition", "")):
                return part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", "ignore")
        return ""
    return msg.get_payload(decode=True).decode(msg.get_content_charset() or "utf-8", "ignore")


def _fresh(text):
    """Only the new part of a reply (drop the quoted thread)."""
    lines = []
    for ln in text.splitlines():
        if ln.startswith(">") or re.match(r"^On .+ wrote:$", ln.strip()) or ln.strip().startswith("From:"):
            break
        lines.append(ln)
    return "\n".join(lines).strip()[:2000]


def check_inbox(hub, notify=print):
    host, user, pw = os.getenv("INBOX_IMAP_HOST"), os.getenv("INBOX_USER"), os.getenv("INBOX_PASS")
    if not (host and user and pw):
        return {"skipped": "INBOX_IMAP_HOST / INBOX_USER / INBOX_PASS not set"}
    S = _load("sell")
    # Replies are matched against Closer deals, and the Closer was removed. Say so rather than
    # reporting "0 replies", which would read as "nobody answered".
    if not getattr(hub, "closer", None):
        return {"skipped": "the Closer was removed, so there are no deals to match replies "
                           "against. Set up a replacement lead store before using this."}
    deals = {d["email"].lower(): d for d in hub.closer.snapshot()["deals"] if d.get("email")}
    done = {"replies": 0, "stops": 0, "interested": 0, "unmatched": 0}
    M = imaplib.IMAP4_SSL(host)
    M.login(user, pw)
    M.select("INBOX")
    _, ids = M.search(None, "UNSEEN")
    for i in ids[0].split():
        _, data = M.fetch(i, "(BODY.PEEK[])")   # peek: other mail in this inbox stays unread
        msg = email.message_from_bytes(data[0][1])
        sender = parseaddr(msg.get("From", ""))[1].lower()
        subject = str(make_header(decode_header(msg.get("Subject", ""))))
        text = _fresh(_body(msg))
        deal = deals.get(sender)
        if not deal:
            done["unmatched"] += 1
            continue
        M.store(i, "+FLAGS", "\\Seen")
        if AUTO.search(subject + " " + text):
            continue
        if STOP.search(text):
            S.suppress(sender)
            hub.closer.update_lead(deal["id"], stage="lost", stopped=True)
            done["stops"] += 1
            continue
        if YES.search(text):
            hub.closer.update_lead(deal["id"], interest="pilot_yes")
            done["interested"] += 1
            notify(f"INTERESTED: {deal['name']} ({sender}) about {deal.get('product')}: “{text[:300]}”")
        hub.closer.record_reply(deal["id"], text)
        done["replies"] += 1
    M.logout()
    return done
