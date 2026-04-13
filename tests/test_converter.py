import pytest
from converter import chunk_text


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
