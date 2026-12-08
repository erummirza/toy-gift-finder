"""Shop contact details: loaded from shop_info.json, validated, and turned into
a block of text for the bot's instructions. The bot may only quote what is here."""
import json
import logging
import re
from pathlib import Path

log = logging.getLogger("giftfinder")
FIELDS = ["shop_name", "whatsapp", "phone", "email", "hours", "website", "address"]


def load_shop_info(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    info = {k: str(data.get(k, "") or "").strip() for k in FIELDS}

    # WhatsApp: international format, digits only (e.g. 923001234567)
    raw = info["whatsapp"]
    digits = re.sub(r"\D", "", raw)
    if raw and (digits.startswith("0") or not 8 <= len(digits) <= 15):
        log.warning("shop_info.json: whatsapp %r ignored. Use international format "
                    "without a leading 0, e.g. +92 300 1234567", raw)
        digits = ""
    info["whatsapp"] = digits

    if info["email"] and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", info["email"]):
        log.warning("shop_info.json: email %r ignored (not a valid address)", info["email"])
        info["email"] = ""
    if info["website"] and not info["website"].startswith(("http://", "https://")):
        log.warning("shop_info.json: website %r ignored (must start with https://)", info["website"])
        info["website"] = ""
    return info


def has_contact(info):
    return any(info[k] for k in ("whatsapp", "phone", "email", "website"))


def contact_block(info):
    name = f"Shop: {info['shop_name']}\n" if info["shop_name"] else ""
    if not has_contact(info):
        return name + "SHOP CONTACT DETAILS: none configured."
    lines = []
    if info["whatsapp"]:
        lines.append(f"WhatsApp: +{info['whatsapp']} (link: https://wa.me/{info['whatsapp']})")
    if info["phone"]:
        lines.append(f"Phone: {info['phone']}")
    if info["email"]:
        lines.append(f"Email: {info['email']}")
    if info["website"]:
        lines.append(f"Website: {info['website']}")
    if info["address"]:
        lines.append(f"Address: {info['address']}")
    lines.append(f"Opening hours: {info['hours']}" if info["hours"]
                 else "Opening hours: not provided (say you do not have them; never guess)")
    return name + "SHOP CONTACT DETAILS (use only these):\n" + "\n".join(lines)
