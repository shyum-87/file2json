import pytest
from unittest.mock import patch, MagicMock, patch as mock_patch
import converter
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


def test_extract_pptx(tmp_path):
    mock_shape1 = MagicMock()
    mock_shape1.has_text_frame = True
    mock_para = MagicMock()
    mock_para.text = "슬라이드 1 텍스트"
    mock_shape1.text_frame.paragraphs = [mock_para]

    mock_shape2 = MagicMock()
    mock_shape2.has_text_frame = False

    mock_slide1 = MagicMock()
    mock_slide1.shapes = [mock_shape1, mock_shape2]

    mock_shape3 = MagicMock()
    mock_shape3.has_text_frame = True
    mock_para2 = MagicMock()
    mock_para2.text = "슬라이드 2 텍스트"
    mock_shape3.text_frame.paragraphs = [mock_para2]
    mock_slide2 = MagicMock()
    mock_slide2.shapes = [mock_shape3]

    mock_prs = MagicMock()
    mock_prs.slides = [mock_slide1, mock_slide2]
    mock_prs.core_properties.author = "김철수"
    mock_prs.core_properties.title = "발표자료"

    dummy_file = tmp_path / "test.pptx"
    dummy_file.write_bytes(b"")

    with patch("converter.Presentation", return_value=mock_prs):
        segments, meta = extract_pptx(dummy_file)

    assert len(segments) == 2
    assert segments[0][0] == 1
    assert "슬라이드 1 텍스트" in segments[0][1]
    assert segments[1][0] == 2
    assert "슬라이드 2 텍스트" in segments[1][1]
    assert meta["author"] == "김철수"
    assert meta["title"] == "발표자료"


def test_extract_pdf(tmp_path):
    mock_page1 = MagicMock()
    mock_page1.extract_text.return_value = "1페이지 내용입니다."
    mock_page2 = MagicMock()
    mock_page2.extract_text.return_value = "2페이지 내용입니다."
    mock_page3 = MagicMock()
    mock_page3.extract_text.return_value = None  # 텍스트 없는 페이지

    mock_pdf = MagicMock()
    mock_pdf.__enter__ = lambda s: mock_pdf
    mock_pdf.__exit__ = MagicMock(return_value=False)
    mock_pdf.pages = [mock_page1, mock_page2, mock_page3]

    dummy_file = tmp_path / "test.pdf"
    dummy_file.write_bytes(b"")

    with patch("converter.pdfplumber.open", return_value=mock_pdf):
        segments, meta = extract_pdf(dummy_file)

    assert len(segments) == 2
    assert segments[0] == (1, "1페이지 내용입니다.")
    assert segments[1] == (2, "2페이지 내용입니다.")
    assert meta["author"] is None
    assert meta["title"] is None


def test_convert_file_unsupported(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("내용")
    config = {"chunking": {"chunk_size": 500, "overlap": 50}, "document": {"default_language": "ko"}}
    with pytest.raises(ValueError, match="지원하지 않는 파일 형식"):
        convert_file(f, config)


def test_convert_file_empty_text(tmp_path):
    f = tmp_path / "test.docx"
    f.write_bytes(b"")
    config = {"chunking": {"chunk_size": 500, "overlap": 50}, "document": {"default_language": "ko"}}
    mock_extractor = MagicMock(return_value=([(None, "")], {"author": None, "title": None}))
    with patch.dict("converter.EXTRACTORS", {".docx": mock_extractor}):
        with patch("converter.get_file_metadata", return_value={"file_size_kb": 0.0, "created_at": "2026-01-01T00:00:00"}):
            with pytest.raises(ValueError, match="텍스트를 추출할 수 없습니다"):
                convert_file(f, config)


def test_convert_file_docx(tmp_path):
    f = tmp_path / "report.docx"
    f.write_bytes(b"")
    config = {"chunking": {"chunk_size": 10, "overlap": 2}, "document": {"default_language": "ko"}}

    fake_text = "가" * 25
    mock_extractor = MagicMock(return_value=([(None, fake_text)], {"author": "홍길동", "title": "보고서"}))
    with patch.dict("converter.EXTRACTORS", {".docx": mock_extractor}):
        with patch("converter.get_file_metadata", return_value={"file_size_kb": 1.5, "created_at": "2026-01-01T00:00:00"}):
            result = convert_file(f, config)

    assert result["source"] == "report.docx"
    assert result["file_type"] == "docx"
    assert result["author"] == "홍길동"
    assert result["title"] == "보고서"
    assert result["language"] == "ko"
    assert result["total_chars"] == 25
    assert result["total_chunks"] == len(result["chunks"])
    assert result["chunks"][0]["position"] == "first"
    assert result["chunks"][-1]["position"] == "last"
    for chunk in result["chunks"][1:-1]:
        assert chunk["position"] == "middle"
    for chunk in result["chunks"]:
        assert chunk["page"] is None


def test_convert_file_pdf_page_numbers(tmp_path):
    f = tmp_path / "doc.pdf"
    f.write_bytes(b"")
    config = {"chunking": {"chunk_size": 500, "overlap": 50}, "document": {"default_language": "ko"}}

    mock_extractor = MagicMock(return_value=(
        [(1, "1페이지 내용"), (2, "2페이지 내용")],
        {"author": None, "title": None}
    ))
    with patch.dict("converter.EXTRACTORS", {".pdf": mock_extractor}):
        with patch("converter.get_file_metadata", return_value={"file_size_kb": 2.0, "created_at": "2026-01-01T00:00:00"}):
            result = convert_file(f, config)

    pages = [c["page"] for c in result["chunks"]]
    assert 1 in pages
    assert 2 in pages


def test_convert_file_language_detected_korean(tmp_path):
    """한국어 텍스트는 language가 'ko'로 감지됨"""
    f = tmp_path / "report.docx"
    f.write_bytes(b"")
    config = {"chunking": {"chunk_size": 500, "overlap": 50}, "document": {"default_language": "en"}}
    korean_text = "이 문서는 사내 보안 정책에 관한 내용을 담고 있습니다. 모든 직원은 반드시 숙지해야 합니다."
    mock_extractor = MagicMock(return_value=([(None, korean_text)], {"author": None, "title": None}))
    with patch.dict("converter.EXTRACTORS", {".docx": mock_extractor}):
        with patch("converter.get_file_metadata", return_value={"file_size_kb": 1.0, "created_at": "2026-01-01T00:00:00"}):
            result = convert_file(f, config)
    assert result["language"] == "ko"


def test_convert_file_language_fallback_on_error(tmp_path):
    """언어 감지 실패 시 default_language로 폴백"""
    from langdetect import LangDetectException
    f = tmp_path / "report.docx"
    f.write_bytes(b"")
    config = {"chunking": {"chunk_size": 500, "overlap": 50}, "document": {"default_language": "ko"}}
    mock_extractor = MagicMock(return_value=([(None, "!!!###")], {"author": None, "title": None}))
    with patch.dict("converter.EXTRACTORS", {".docx": mock_extractor}):
        with patch("converter.get_file_metadata", return_value={"file_size_kb": 1.0, "created_at": "2026-01-01T00:00:00"}):
            with patch("converter.langdetect_detect", side_effect=LangDetectException(0, "감지 실패")):
                result = convert_file(f, config)
    assert result["language"] == "ko"


def test_save_json(tmp_path):
    import json as json_module
    data = {
        "source": "report.pdf",
        "file_type": "pdf",
        "chunks": [{"chunk_id": 0, "text": "내용"}]
    }
    out_path = save_json(data, tmp_path)
    assert out_path.exists()
    assert out_path.name == "report.json"
    loaded = json_module.loads(out_path.read_text(encoding="utf-8"))
    assert loaded["source"] == "report.pdf"
    assert loaded["chunks"][0]["text"] == "내용"


def test_save_json_creates_output_dir(tmp_path):
    output_dir = tmp_path / "new_output"
    data = {"source": "test.docx", "chunks": []}
    out_path = save_json(data, output_dir)
    assert output_dir.exists()
    assert out_path.exists()


def test_save_json_unicode(tmp_path):
    import json as json_module
    data = {"source": "문서.pdf", "chunks": [{"text": "한글 텍스트"}]}
    out_path = save_json(data, tmp_path)
    raw = out_path.read_text(encoding="utf-8")
    assert "한글 텍스트" in raw
