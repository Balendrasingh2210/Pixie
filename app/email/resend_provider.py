"""Resend implementation of the EmailProvider interface.

Inbound flow: the webhook gives us only metadata + an id. `fetch_email` turns that id
into the full, structured message via Resend's API (the `resend.Emails.get` call).
"""
import logging

import resend

from app.config import settings
from app.email.base import EmailProvider, ParsedEmail

logger = logging.getLogger(__name__)


class ResendProvider(EmailProvider):
    def __init__(self, api_key: str | None = None) -> None:
        resend.api_key = api_key or settings.resend_api_key

    def parse_webhook(self, payload: dict) -> str | None:
        if payload.get("type") != "email.received":
            return None
        data = payload.get("data") or {}
        # Resend has used both keys across payload shapes; accept either.
        return data.get("email_id") or data.get("id")

    def fetch_email(self, email_id: str) -> ParsedEmail:
        # Inbound mail lives under the received-emails resource
        # (GET /emails/receiving/{id}) — NOT resend.Emails.get(), which is for
        # emails you *sent* and 404s ("Email not found") on an inbound id.
        raw = resend.Emails.Receiving.get(email_id)
        return ParsedEmail(
            id=raw.get("id", email_id),
            **{"from": raw.get("from", "")},
            to=raw.get("to") or [],
            cc=raw.get("cc") or [],
            subject=raw.get("subject", ""),
            text=raw.get("text"),
            html=raw.get("html"),
            reply_to=raw.get("reply_to") or [],
            message_id=raw.get("message_id", ""),
            attachments=raw.get("attachments") or [],
        )

    def send(
        self,
        *,
        from_addr: str,
        to: list[str],
        subject: str,
        text: str | None = None,
        html: str | None = None,
        headers: dict | None = None,
    ) -> str:
        params: dict = {"from": from_addr, "to": to, "subject": subject}
        if text is not None:
            params["text"] = text
        if html is not None:
            params["html"] = html
        if headers:
            params["headers"] = headers
        result = resend.Emails.send(params)
        return result.get("id", "")
