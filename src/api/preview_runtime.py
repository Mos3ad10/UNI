"""One local cascade instance shared by the API endpoints."""

import threading

from src.api.chat_service import chat
from src.api.preview_schemas import PreviewResponse
from src.common.config import ROOT, DataConfig, load_config
from src.data.engine import connect, literal
from src.service.course_loader import load_cascade


class PreviewBusyError(RuntimeError):
    pass


class PreviewRuntime:
    def __init__(self):
        self.lock = threading.RLock()
        self.cascade = self.con = None
        self.busy = False
        self.language_model = None

    def initialize(self):
        with self.lock:
            if self.cascade is None:
                self.con = connect(
                    load_config(ROOT / "configs/data.yaml", DataConfig),
                    ROOT / ".cache/ui_preview/duckdb",
                )
                try:
                    self.cascade = load_cascade("full", self.con)
                except Exception:
                    self.con.close()
                    self.con = None
                    raise

    def status(self):
        return {
            "app": "movie-recommender-test-preview",
            "ready": self.cascade is not None,
            "cascade_loaded": self.cascade is not None,
            "ranker_loaded": self.cascade is not None and self.cascade.ranker is not None,
            "busy": self.busy,
        }

    def search(self, text, limit):
        if not self.lock.acquire(blocking=False):
            raise PreviewBusyError("A recommendation is already running. Try again shortly.")
        try:
            rows = [
                m
                for m in self.cascade.metadata.values()
                if text.casefold() in m["title"].casefold()
            ]
            rows.sort(
                key=lambda m: (
                    not m["title"].casefold().startswith(text.casefold()),
                    m["title"],
                    m["movieId"],
                )
            )
            return [
                {"movie_id": m["movieId"], "title": m["title"], "year": m["year"]}
                for m in rows[:limit]
            ]
        finally:
            self.lock.release()

    def history(self, user, limit):
        if not self.lock.acquire(blocking=False):
            raise PreviewBusyError("A recommendation is already running. Try again shortly.")
        try:
            rows = self.con.execute(
                "SELECT movieId,rating,timestamp FROM read_parquet("
                + literal(self.cascade.split / "train.parquet")
                + ") WHERE userId=? ORDER BY timestamp DESC,movieId DESC LIMIT ?",
                [user, limit],
            ).fetchall()
            return [
                {
                    "movie_id": m,
                    "title": self.cascade.metadata[m]["title"],
                    "rating": r,
                    "timestamp": t,
                }
                for m, r, t in rows
            ]
        finally:
            self.lock.release()

    def recommend(self, request):
        if not self.lock.acquire(blocking=False):
            raise PreviewBusyError("A recommendation is already running. Wait for it to finish.")
        self.busy = True
        try:
            return PreviewResponse(results=[self.cascade.recommend(request)])
        finally:
            self.busy = False
            self.lock.release()

    def chat(self, request):
        if not self.lock.acquire(blocking=False):
            raise PreviewBusyError("A recommendation is already running. Wait for it to finish.")
        self.busy = True
        try:
            if self.language_model is None:
                from src.llm.local_qwen import LocalQwen

                self.language_model = LocalQwen()
            return chat(self, self.language_model, request)
        finally:
            self.busy = False
            self.lock.release()

    def close(self):
        with self.lock:
            if self.con is not None:
                self.con.close()
