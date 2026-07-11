"""Swappable email layer.

`EmailProvider` is the interface every provider (Resend, SES, ...) implements so the
rest of the app never depends on a specific vendor. `ParsedEmail` is the normalized,
provider-agnostic shape the agent consumes.
"""
from abc import ABC, abstractmethod

from pydantic import BaseModel, Field


class ParsedEmail(BaseModel):
    """A fully-fetched inbound email, normalized across providers."""

    id: str
    from_: str = Field(default="", alias="from")
    to: list[str] = Field(default_factory=list)
    cc: list[str] = Field(default_factory=list)
    subject: str = ""
    text: str | None = None
    html: str | None = None
    reply_to: list[str] = Field(default_factory=list)
    message_id: str = ""  # RFC Message-ID, for threading replies (In-Reply-To)
    attachments: list[dict] = Field(default_factory=list)

    # allow constructing with either `from_=` or `from=`
    model_config = {"populate_by_name": True}


class EmailProvider(ABC):
    @abstractmethod
    def parse_webhook(self, payload: dict) -> str | None:
        """Extract the inbound email id from a webhook payload.

        Returns the id for an inbound (`email.received`) event, otherwise None.
        """

    @abstractmethod
    def fetch_email(self, email_id: str) -> ParsedEmail:
        """Fetch the full, structured email content for an id."""

    @abstractmethod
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
        """Send an email. Returns the provider message id."""

    def reply(
        self,
        email: "ParsedEmail",
        *,
        from_addr: str,
        text: str | None = None,
        html: str | None = None,
    ) -> str:
        """Reply to an inbound email, threaded into the original conversation.

        Provider-agnostic: composes the `Re:` subject, targets the sender (or the
        Reply-To if present), and sets In-Reply-To/References so the reply lands in
        the same thread. Delegates the actual send to `send`.
        """
        subject = email.subject or ""
        if not subject.lower().startswith("re:"):
            subject = f"Re: {subject}"

        headers: dict = {}
        if email.message_id:
            headers["In-Reply-To"] = email.message_id
            headers["References"] = email.message_id

        return self.send(
            from_addr=from_addr,
            to=email.reply_to or [email.from_],
            subject=subject,
            text=text,
            html=html,
            headers=headers or None,
        )
