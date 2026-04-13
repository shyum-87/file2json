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


def extract_docx(file_path: Path) -> tuple[list[tuple[Optional[int], str]], dict]:
    """docx에서 텍스트와 메타데이터 추출. 전체 본문을 단일 세그먼트로 반환."""
    doc = DocxDocument(str(file_path))
    text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    author = doc.core_properties.author or None
    title = doc.core_properties.title or None
    return [(None, text)], {"author": author, "title": title}


def extract_xlsx(file_path: Path) -> tuple[list[tuple[Optional[int], str]], dict]:
    """xlsx에서 모든 시트의 셀 텍스트 추출. 전체를 단일 세그먼트로 반환."""
    wb = openpyxl.load_workbook(str(file_path), read_only=True, data_only=True)
    rows_text = []
    for sheet in wb.worksheets:
        for row in sheet.iter_rows(values_only=True):
            row_str = " ".join(str(cell) for cell in row if cell is not None)
            if row_str.strip():
                rows_text.append(row_str)
    text = "\n".join(rows_text)
    return [(None, text)], {"author": None, "title": None}


def extract_pptx(file_path: Path) -> tuple[list[tuple[Optional[int], str]], dict]:
    raise NotImplementedError


def extract_pdf(file_path: Path) -> tuple[list[tuple[int, str]], dict]:
    raise NotImplementedError


EXTRACTORS = {
    ".docx": extract_docx,
    ".xlsx": extract_xlsx,
    ".xls": extract_xlsx,
    ".pptx": extract_pptx,
    ".pdf": extract_pdf,
}


def convert_file(file_path: Path, config: dict) -> dict:
    raise NotImplementedError


def save_json(data: dict, output_dir: Path) -> Path:
    raise NotImplementedError


def get_file_metadata(file_path: Path) -> dict:
    """OS 파일 속성에서 크기와 생성일시 추출."""
    stat = file_path.stat()
    return {
        "file_size_kb": round(stat.st_size / 1024, 2),
        "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
    }
