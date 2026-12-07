from __future__ import annotations

from app.worker.celery_app import celery_app, ping  # noqa: F401  (re-export for autodiscover)
