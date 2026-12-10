import logging
from email.utils import formataddr, parseaddr
from typing import TypedDict

from app.config.environment import Environment
from app.config.settings import settings

logger = logging.getLogger(__name__)

PRODUCT_NAME = "C&S Tools"


class EmailAttachment(TypedDict):
    filename: str
    content: str  # base64; plain strings keep the Celery payload JSON-safe


def from_header(from_name: str | None = None) -> str:
    """The From header. With ``from_name`` the sender reads
    "Ryan Nutting via C&S Tools" on our usual address, so recipients see who it
    came from. (Mail can only come from a domain verified with Resend, so it
    can't be the person's own address.)"""
    if not from_name or not from_name.strip():
        return settings.EMAIL_FROM
    _, address = parseaddr(settings.EMAIL_FROM)
    return formataddr((f"{from_name.strip()} via {PRODUCT_NAME}", address))


def send_email(
    to: str | list[str],
    subject: str,
    html: str,
    *,
    from_name: str | None = None,
    attachments: list[EmailAttachment] | None = None,
) -> None:
    """Send one email. A list in ``to`` puts every address on the same email.

    ``from_name`` shows a person as the sender (see ``from_header``).
    """
    env = Environment.current()
    to_list = [to] if isinstance(to, str) else list(to)
    shown = ", ".join(to_list)

    # Non-production environments (local, staging) redirect all outgoing mail to
    # LOCAL_EMAIL_TO so we never email real users while testing. The subject is
    # tagged with the environment and the original recipient so redirected mail
    # is unambiguous when it all lands in one inbox.
    if env.redirects_email:
        if not settings.LOCAL_EMAIL_TO:
            logger.info(
                "Email suppressed (%s env, LOCAL_EMAIL_TO not set): to=%s subject=%r",
                env.value,
                shown,
                subject,
            )
            return
        recipients = [settings.LOCAL_EMAIL_TO]
        subject = f"[{env.value.upper()} → {shown}] {subject}"
    else:
        recipients = to_list

    if not settings.RESEND_API_KEY:
        logger.info(
            "Email suppressed (RESEND_API_KEY not set): to=%s subject=%r attachments=%d\n%s",
            ", ".join(recipients),
            subject,
            len(attachments or []),
            html,
        )
        return

    import resend

    resend.api_key = settings.RESEND_API_KEY
    params = {
        "from": from_header(from_name),
        "to": recipients if len(recipients) > 1 else recipients[0],
        "subject": subject,
        "html": html,
    }
    if settings.EMAIL_REPLY_TO:
        params["reply_to"] = settings.EMAIL_REPLY_TO
    if attachments:
        params["attachments"] = [dict(a) for a in attachments]
    resend.Emails.send(params)
