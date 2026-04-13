# converter.py
import yaml
import json
from pathlib import Path
from datetime import datetime
from typing import Optional

from docx import Document as DocxDocument
from pptx import Presentation
import openpyxl
import pdfplumber


def load_config(config_path: str = "config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[dict]:
    """텍스트를 고정 글자 수 단위로 분할 (overlap 포함). page/position은 호출자가 설정."""
    if not text:
        return []

    chunks = []
    start = 0
    chunk_id = 0
    total = len(text)

    while start < total:
        end = min(start + chunk_size, total)
        chunks.append({
            "chunk_id": chunk_id,
            "text": text[start:end],
            "char_start": start,
            "char_end": end,
        })
        if end >= total:
            break
        start = end - overlap
        chunk_id += 1

    return chunks


def get_file_metadata(file_path: Path) -> dict:
    """OS 파일 속성에서 크기와 생성일시 추출."""
    stat = file_path.stat()
    return {
        "file_size_kb": round(stat.st_size / 1024, 2),
        "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
    }
