"""FastAPI app entry. Mounts routes."""
import logging

from fastapi import FastAPI

from app.api import webhooks

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="agent-bot")

app.include_router(webhooks.router)


@app.get("/health")
def health():
    return {"status": "ok"}
