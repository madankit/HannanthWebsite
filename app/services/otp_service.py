from datetime import datetime, timedelta
from sqlalchemy import select, insert, update
from sqlalchemy.orm import Session
from app.db.schema import otp_logins
from app.core.config import settings
import logging, random, requests

logger = logging.getLogger("otp-service")
GRAPH_BASE = "https://graph.facebook.com/v20.0"


def _gen_numeric_code(n: int = 6) -> str:
    return "".join(str(random.randint(0, 9)) for _ in range(n))


def _send_whatsapp_text(phone_e164: str, otp_code: str, body: str | None = None) -> None:
    """
    Send OTP via WhatsApp Cloud API.

    If WHATSAPP_TEMPLATE_NAME is set (e.g. 'hello_world'):
        - Sends a template message and passes OTP as {{1}} in the body.
    If WHATSAPP_TEMPLATE_NAME is empty:
        - Sends a plain text message with the body text.

    NOTE:
    - For template mode your template MUST have at least one {{1}} variable
      in the body. If 'hello_world' has no variables, either:
        * Edit the template to add {{1}}, OR
        * Leave WHATSAPP_TEMPLATE_NAME empty to use plain text fallback.
    """
    if not (settings.WHATSAPP_TOKEN and settings.WHATSAPP_PHONE_NUMBER_ID):
        logger.warning("WhatsApp creds not set; skipping actual send")
        return

    url = f"{GRAPH_BASE}/{settings.WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {settings.WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }

    if settings.WHATSAPP_TEMPLATE_NAME:
        # Template with OTP as first body parameter ({{1}})
        payload = {
            "messaging_product": "whatsapp",
            "to": phone_e164,
            "type": "template",
            "template": {
                "name": settings.WHATSAPP_TEMPLATE_NAME,
                "language": {"code": settings.WHATSAPP_TEMPLATE_LANG},
                "components": [
                    {
                        "type": "body",
                        "parameters": [
                            {"type": "text", "text": otp_code}
                        ],
                    }
                ],
            },
        }
    else:
        # Plain text fallback (no template)
        if body is None:
            body = f"{settings.WHATSAPP_SENDER_NAME}: Your verification code is {otp_code}. It is valid for 48 hours."
        payload = {
            "messaging_product": "whatsapp",
            "to": phone_e164,
            "type": "text",
            "text": {"body": body},
        }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=15)
        if resp.status_code >= 300:
            logger.error(
                "WhatsApp send failed | %s: %s", resp.status_code, resp.text
            )
        else:
            logger.info("WhatsApp message queued | to=%s", phone_e164)
    except Exception:
        logger.exception("WhatsApp send exception")


def send_otp(
    session: Session,
    phone_e164: str,
    device_id: str,
    *,
    enforce_cooldown: bool = True,
) -> str:
    """
    Generate + send an OTP via WhatsApp and store it in otp_logins.

    - If enforce_cooldown=True  ➜ apply 48h cooldown (for SIGNUP).
    - If enforce_cooldown=False ➜ no cooldown (for LOGIN).
    """

    phone_e164 = phone_e164.strip()
    now = datetime.utcnow()

    # 1) Optional 48h cooldown check
    latest = session.execute(
        select(otp_logins)
        .where(otp_logins.c.phone_e164 == phone_e164)
        .order_by(otp_logins.c.created_at.desc())
        .limit(1)
    ).fetchone()

    if enforce_cooldown and latest:
        age = now - latest.created_at
        if age < timedelta(hours=48) and latest.device_id == device_id:
            remaining = timedelta(hours=48) - age
            return (
                f"OTP already sent. Try again after "
                f"{int(remaining.total_seconds() // 3600)} hours."
            )

    # 2) Generate and store new OTP
    code = _gen_numeric_code(6)
    expires_at = now + timedelta(minutes=10)

    session.execute(
        insert(otp_logins).values(
            user_id=None,
            phone_e164=phone_e164,
            otp_code=code,
            device_id=device_id,
            created_at=now,
            expires_at=expires_at,
            verified_at=None,
        )
    )
    session.commit()

    # 3) Send via WhatsApp
    body = (
        f"{settings.WHATSAPP_SENDER_NAME}: Your verification code is {code}. "
        "It is valid for 10 minutes."
    )
    _send_whatsapp_text(phone_e164, body)

    return "OTP sent."


def verify_otp(
    session: Session, phone_e164: str, device_id: str, otp_code: str
) -> bool:
    now = datetime.utcnow()
    row = (
        session.execute(
            select(otp_logins)
            .where(
                otp_logins.c.phone_e164 == phone_e164,
                otp_logins.c.device_id == device_id,
                otp_logins.c.otp_code == otp_code,
                otp_logins.c.expires_at >= now,
                otp_logins.c.verified_at.is_(None),
            )
            .order_by(otp_logins.c.created_at.desc())
            .limit(1)
        ).fetchone()
    )

    if not row:
        return False

    session.execute(
        update(otp_logins)
        .where(otp_logins.c.id == row.id)
        .values(verified_at=now)
    )
    return True
