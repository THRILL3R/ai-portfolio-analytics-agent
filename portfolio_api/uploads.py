"""Short-lived, in-memory registry of uploaded portfolios. Each upload gets its own temporary database."""

from __future__ import annotations

import secrets
import tempfile
import threading
import time
from collections import OrderedDict
from pathlib import Path
from typing import Optional, Tuple

from portfolio_agent.upload import build_upload_database, parse_holdings_csv

from .service import PortfolioService

MAX_UPLOADS = 5
UPLOAD_TTL_SECONDS = 3600


class UploadStore:
    def __init__(self, base: PortfolioService) -> None:
        self._base = base  # settings (Gemini, classifier) are shared with the sample-data service
        self._lock = threading.Lock()
        self._dir: Optional[tempfile.TemporaryDirectory] = None
        self._items: "OrderedDict[str, Tuple[float, PortfolioService, Path]]" = OrderedDict()

    def add(self, text: str) -> Tuple[str, int]:
        holdings = parse_holdings_csv(text)
        upload_id = secrets.token_urlsafe(24)  # unguessable: it is the only thing that grants access
        with self._lock:
            if self._dir is None:
                self._dir = tempfile.TemporaryDirectory(prefix="portfolio_upload_", ignore_cleanup_errors=True)
            path = Path(self._dir.name) / f"{upload_id}.db"
            build_upload_database(holdings, path)
            service = PortfolioService(db_path=path, use_llm=self._base.use_llm, use_intent_classifier=False)
            service.agent.intent_classifier = self._base.agent.intent_classifier
            self._items[upload_id] = (time.monotonic(), service, path)
            self._prune()
        return upload_id, len(holdings)

    def get(self, upload_id: str) -> Optional[PortfolioService]:
        with self._lock:
            self._prune()
            item = self._items.get(upload_id)
            return item[1] if item else None

    def remove(self, upload_id: str) -> bool:
        with self._lock:
            return self._drop(upload_id)

    def _prune(self) -> None:
        cutoff = time.monotonic() - UPLOAD_TTL_SECONDS
        for key, (created, _, _) in list(self._items.items()):
            if created < cutoff:
                self._drop(key)
        while len(self._items) > MAX_UPLOADS:
            self._drop(next(iter(self._items)))

    def _drop(self, upload_id: str) -> bool:
        item = self._items.pop(upload_id, None)
        if item is None:
            return False
        _, service, path = item
        service.close()
        path.unlink(missing_ok=True)
        return True

    def close(self) -> None:
        with self._lock:
            for key in list(self._items):
                self._drop(key)
            if self._dir is not None:
                self._dir.cleanup()
                self._dir = None
