"""Webhook endpoints. Resend calls POST /webhooks/email on inbound mail."""
import logging

from fastapi import APIRouter, BackgroundTasks, Request

from app.config import settings
from app.email.resend_provider import ResendProvider

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

provider = ResendProvider()


def process_inbound_email(email_id: str) -> None:
    """Fetch the full email by id and hand it to the agent.

    Runs after the HTTP response is returned, so a slow fetch never delays Resend.
    (Sync def -> Starlette runs it in a threadpool, off the event loop.)
    """
    try:
        email = provider.fetch_email(email_id)
    except Exception as e:
        logger.error("Failed to fetch inbound email id=%s: %s", email_id, e)
        return

    logger.info(
        "Parsed inbound email id=%s from=%s subject=%r (%d chars text, %d attachments)",
        email.id,
        email.from_,
        email.subject,
        len(email.text or ""),
        len(email.attachments),
    )

    # TODO: hand `email` (ParsedEmail) to the agent loop (app/agent/loop.py).
    # For now, a hardcoded auto-reply so the end-to-end round trip works.
    try:
        reply_id = provider.reply(
            email,
            from_addr=settings.agent_from_address,
            text=(
                "Hi! Thanks for your email — I received it and I'm on it.\n\n"
                "— Agent 🤖"
            ),
        )
        logger.info("Sent reply id=%s to=%s", reply_id, email.reply_to or email.from_)
    except Exception as e:
        logger.error("Failed to send reply for id=%s: %s", email.id, e)


@router.post("/email")
async def receive_email(request: Request, background_tasks: BackgroundTasks):
    """Triggered by Resend whenever an email is received.

    Keep the response fast and 2xx so Resend marks the delivery as successful, then
    do the fetch -> parse -> agent work in the background.
    """
    event = await request.json()
    logger.info("Received Resend webhook: type=%s", event.get("type"))

    email_id = provider.parse_webhook(event)
    if email_id:
        background_tasks.add_task(process_inbound_email, email_id)
        return {"status": "accepted", "email_id": email_id}

    return {}
