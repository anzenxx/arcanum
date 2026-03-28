import os
import re

try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

try:
    import chardet
    CHARDET_AVAILABLE = True
except ImportError:
    CHARDET_AVAILABLE = False

CHUNK_TARGET_CHARS = 3000  # ~750-900 tokens per chunk


def read_file(file_path: str) -> str:
    """Read .txt or .docx file, return plain text."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".docx":
        return _read_docx(file_path)
    elif ext == ".txt":
        return _read_txt(file_path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def _read_txt(path: str) -> str:
    if CHARDET_AVAILABLE:
        with open(path, "rb") as f:
            raw = f.read()
        enc = chardet.detect(raw).get("encoding") or "utf-8"
        return raw.decode(enc, errors="replace")
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def _read_docx(path: str) -> str:
    if not DOCX_AVAILABLE:
        raise ImportError("python-docx is required for .docx files. Run: pip install python-docx")
    doc = Document(path)
    paragraphs = [p.text for p in doc.paragraphs]
    return "\n".join(paragraphs)


def split_into_chunks(text: str, target_chars: int = CHUNK_TARGET_CHARS) -> list[str]:
    """
    Split text into chunks at paragraph boundaries.
    Each chunk is roughly target_chars characters.
    Never splits mid-paragraph.
    """
    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Split into paragraphs (blank line separators)
    paragraphs = re.split(r"\n{2,}", text.strip())
    paragraphs = [p.strip() for p in paragraphs if p.strip()]

    chunks = []
    current_chunk = []
    current_len = 0

    for para in paragraphs:
        para_len = len(para)

        # If single paragraph exceeds target, split by sentences
        if para_len > target_chars * 1.5:
            if current_chunk:
                chunks.append("\n\n".join(current_chunk))
                current_chunk = []
                current_len = 0
            sentence_chunks = _split_long_paragraph(para, target_chars)
            chunks.extend(sentence_chunks)
            continue

        if current_len + para_len > target_chars and current_chunk:
            chunks.append("\n\n".join(current_chunk))
            current_chunk = []
            current_len = 0

        current_chunk.append(para)
        current_len += para_len

    if current_chunk:
        chunks.append("\n\n".join(current_chunk))

    return chunks


def _split_long_paragraph(text: str, target_chars: int) -> list[str]:
    """Split a very long paragraph by sentences."""
    sentences = re.split(r'(?<=[.!?])\s+', text)
    chunks = []
    current = []
    current_len = 0

    for s in sentences:
        if current_len + len(s) > target_chars and current:
            chunks.append(" ".join(current))
            current = []
            current_len = 0
        current.append(s)
        current_len += len(s)

    if current:
        chunks.append(" ".join(current))
    return chunks


def estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 chars per token for English."""
    return len(text) // 4


def estimate_cost(chunks: list[str], cached_system_tokens: int = 2000) -> dict:
    """
    Estimate Batch API cost.
    Batch API = 50% discount on standard pricing.
    Sonnet 4.5: $3/$15 per 1M input/output tokens → Batch: $1.5/$7.5
    Prompt caching read: $0.30/1M (Batch: $0.15/1M)
    """
    total_input = sum(estimate_tokens(c) for c in chunks)
    total_output = total_input  # rough estimate: translation ≈ same length
    n = len(chunks)

    # First chunk pays full system prompt, rest use cache
    system_full = cached_system_tokens
    system_cached = cached_system_tokens * (n - 1) if n > 1 else 0

    input_cost = (total_input + system_full) * 1.5 / 1_000_000
    cache_cost = system_cached * 0.15 / 1_000_000
    output_cost = total_output * 7.5 / 1_000_000

    return {
        "chunks": n,
        "input_tokens": total_input,
        "output_tokens": total_output,
        "estimated_cost_usd": round(input_cost + cache_cost + output_cost, 4),
    }
