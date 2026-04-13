import pytest
from unittest.mock import patch, MagicMock
from converter import chunk_text, load_config, get_file_metadata, extract_docx, extract_xlsx, extract_pptx, extract_pdf, convert_file, save_json


def test_chunk_text_empty():
    assert chunk_text("", 500, 50) == []


def test_chunk_text_short():
    """텍스트가 chunk_size보다 짧으면 청크 1개"""
    result = chunk_text("안녕하세요", 500, 50)
    assert len(result) == 1
    assert result[0]["chunk_id"] == 0
    assert result[0]["text"] == "안녕하세요"
    assert result[0]["char_start"] == 0
    assert result[0]["char_end"] == 5


def test_chunk_text_exact_size():
    """텍스트 길이 == chunk_size이면 청크 1개"""
    text = "가" * 500
    result = chunk_text(text, 500, 50)
    assert len(result) == 1


def test_chunk_text_overlap():
    """overlap이 적용되어 두 번째 청크의 시작이 (chunk_size - overlap)"""
    text = "가" * 600
    result = chunk_text(text, 500, 50)
    assert len(result) == 2
    assert result[0]["char_start"] == 0
    assert result[0]["char_end"] == 500
    assert result[1]["char_start"] == 450   # 500 - 50
    assert result[1]["char_end"] == 600


def test_chunk_text_ids_sequential():
    """chunk_id가 0부터 순서대로 증가"""
    text = "가" * 1100
    result = chunk_text(text, 500, 50)
    assert [c["chunk_id"] for c in result] == list(range(len(result)))


def test_load_config(tmp_path):
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text(
        "chunking:\n  chunk_size: 300\n  overlap: 30\n"
        "paths:\n  input_dir: ./files\n  output_dir: ./output\n"
        "document:\n  default_language: ko\n",
        encoding="utf-8"
    )
    config = load_config(str(cfg_file))
    assert config["chunking"]["chunk_size"] == 300
    assert config["chunking"]["overlap"] == 30
    assert config["document"]["default_language"] == "ko"


def test_get_file_metadata(tmp_path):
    f = tmp_path / "test.pdf"
    f.write_bytes(b"dummy content")
    meta = get_file_metadata(f)
    assert "file_size_kb" in meta
    assert "created_at" in meta
    assert meta["file_size_kb"] > 0
    from datetime import datetime
    datetime.fromisoformat(meta["created_at"])  # ISO 형식 확인


def test_extract_docx(tmp_path):
    mock_para1 = MagicMock()
    mock_para1.text = "첫 번째 단락입니다."
    mock_para2 = MagicMock()
    mock_para2.text = ""  # 빈 단락은 제외
    mock_para3 = MagicMock()
    mock_para3.text = "두 번째 단락입니다."

    mock_doc = MagicMock()
    mock_doc.paragraphs = [mock_para1, mock_para2, mock_para3]
    mock_doc.core_properties.author = "홍길동"
    mock_doc.core_properties.title = "테스트 문서"

    dummy_file = tmp_path / "test.docx"
    dummy_file.write_bytes(b"")

    with patch("converter.DocxDocument", return_value=mock_doc):
        segments, meta = extract_docx(dummy_file)

    assert len(segments) == 1
    page_num, text = segments[0]
    assert page_num is None
    assert "첫 번째 단락입니다." in text
    assert "두 번째 단락입니다." in text
    assert meta["author"] == "홍길동"
    assert meta["title"] == "테스트 문서"


def test_extract_docx_no_author(tmp_path):
    mock_doc = MagicMock()
    mock_doc.paragraphs = [MagicMock(text="텍스트")]
    mock_doc.core_properties.author = ""
    mock_doc.core_properties.title = ""

    dummy_file = tmp_path / "test.docx"
    dummy_file.write_bytes(b"")

    with patch("converter.DocxDocument", return_value=mock_doc):
        _, meta = extract_docx(dummy_file)

    assert meta["author"] is None
    assert meta["title"] is None


def test_extract_xlsx(tmp_path):
    mock_sheet = MagicMock()
    mock_sheet.iter_rows.return_value = [
        ("셀A", "셀B"),
        (None,),  # None 셀은 건너뜀
    ]

    mock_wb = MagicMock()
    mock_wb.worksheets = [mock_sheet]

    dummy_file = tmp_path / "test.xlsx"
    dummy_file.write_bytes(b"")

    with patch("converter.openpyxl.load_workbook", return_value=mock_wb):
        segments, meta = extract_xlsx(dummy_file)

    assert len(segments) == 1
    page_num, text = segments[0]
    assert page_num is None
    assert "셀A" in text
    assert "셀B" in text
    assert meta["author"] is None
    assert meta["title"] is None
