"""
Handles all Claude API interactions:
- Standard Messages API (for small/quick translations)
- Batch API (for full chapter translation, 50% cost saving)
- Polling loop for batch completion
"""

import time
import threading
from typing import Callable

import anthropic

MODEL = "claude-sonnet-4-5"
MAX_TOKENS = 4096


def get_client(api_key: str) -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=api_key)


# ── Batch API ─────────────────────────────────────────────

def submit_batch(
    api_key: str,
    chunks: list[str],
    system_blocks: list[dict],
    build_user_msg_fn: Callable[[str, int, int], str],
) -> str:
    """
    Submit a batch job. Returns batch_id.
    Each chunk becomes one request in the batch.
    """
    client = get_client(api_key)

    requests = []
    total = len(chunks)
    for i, chunk in enumerate(chunks):
        requests.append({
            "custom_id": f"chunk_{i:04d}",
            "params": {
                "model": MODEL,
                "max_tokens": MAX_TOKENS,
                "system": system_blocks,
                "messages": [
                    {
                        "role": "user",
                        "content": build_user_msg_fn(chunk, i, total)
                    }
                ],
            }
        })

    batch = client.messages.batches.create(requests=requests)
    return batch.id


def get_batch_status(api_key: str, batch_id: str) -> dict:
    """Returns batch status dict with request_counts."""
    client = get_client(api_key)
    batch = client.messages.batches.retrieve(batch_id)
    return {
        "id": batch.id,
        "processing_status": batch.processing_status,
        "request_counts": {
            "processing": batch.request_counts.processing,
            "succeeded":  batch.request_counts.succeeded,
            "errored":    batch.request_counts.errored,
            "canceled":   batch.request_counts.canceled,
            "expired":    batch.request_counts.expired,
        },
        "ended_at": str(batch.ended_at) if batch.ended_at else None,
    }


def collect_batch_results(api_key: str, batch_id: str) -> dict[str, str]:
    """
    Collect results from a completed batch.
    Returns dict: {custom_id: translated_text}
    """
    client = get_client(api_key)
    results = {}

    for result in client.messages.batches.results(batch_id):
        cid = result.custom_id
        if result.result.type == "succeeded":
            content = result.result.message.content
            text = "".join(
                block.text for block in content if hasattr(block, "text")
            )
            results[cid] = text
        else:
            results[cid] = f"[ОШИБКА: {result.result.type}]"

    return results


def assemble_translation(chunks: list[str], results: dict[str, str]) -> str:
    """Re-assemble chunks in correct order."""
    total = len(chunks)
    parts = []
    for i in range(total):
        cid = f"chunk_{i:04d}"
        parts.append(results.get(cid, f"[ОТСУТСТВУЕТ: {cid}]"))
    return "\n\n".join(parts)


# ── Polling thread ────────────────────────────────────────

class BatchPoller(threading.Thread):
    """
    Background thread that polls a batch job until completion.

    Callbacks:
      on_progress(status_dict)  — called each poll cycle
      on_complete(results_dict) — called when batch finishes
      on_error(error_str)       — called on exception
    """

    def __init__(
        self,
        api_key: str,
        batch_id: str,
        chunks: list[str],
        poll_interval: int = 30,
        on_progress: Callable | None = None,
        on_complete: Callable | None = None,
        on_error: Callable | None = None,
    ):
        super().__init__(daemon=True)
        self.api_key = api_key
        self.batch_id = batch_id
        self.chunks = chunks
        self.poll_interval = poll_interval
        self.on_progress = on_progress or (lambda s: None)
        self.on_complete = on_complete or (lambda r: None)
        self.on_error = on_error or (lambda e: None)
        self._stop_event = threading.Event()

    def stop(self):
        self._stop_event.set()

    def run(self):
        try:
            while not self._stop_event.is_set():
                status = get_batch_status(self.api_key, self.batch_id)
                self.on_progress(status)

                if status["processing_status"] == "ended":
                    results = collect_batch_results(self.api_key, self.batch_id)
                    translation = assemble_translation(self.chunks, results)
                    self.on_complete(translation)
                    return

                self._stop_event.wait(self.poll_interval)

        except Exception as e:
            self.on_error(str(e))


# ── Single message (for preview/test) ────────────────────

def translate_single(
    api_key: str,
    chunk: str,
    system_blocks: list[dict],
    user_message: str,
) -> str:
    """Translate a single chunk synchronously (no batch)."""
    client = get_client(api_key)
    response = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=system_blocks,
        messages=[{"role": "user", "content": user_message}],
    )
    return "".join(
        block.text for block in response.content if hasattr(block, "text")
    )
