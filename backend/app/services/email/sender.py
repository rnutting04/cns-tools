import logging
from typing import TypedDict

from app.config.environment import Environment
from app.config.settings import settings

logger = logging.getLogger(__name__)


class EmailAttachment(TypedDict):
    filename: str
    content: str  # base64; plain strings keep the Celery payload JSON-safe


def send_email(
    to: str | list[str],
    subject: str,
    html: str,
    *,
    reply_to: str | None = None,
    attachments: list[EmailAttachment] | None = None,
) -> None:
    """Send one email. A list in ``to`` puts every address on the same email.

    ``reply_to`` overrides the default EMAIL_REPLY_TO for this message (used so
    replies to a request go back to the person who submitted it).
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
        "from": settings.EMAIL_FROM,
        "to": recipients if len(recipients) > 1 else recipients[0],
        "subject": subject,
        "html": html,
    }
    reply = reply_to or settings.EMAIL_REPLY_TO
    if reply:
        params["reply_to"] = reply
    if attachments:
        params["attachments"] = [dict(a) for a in attachments]
    resend.Emails.send(params)
