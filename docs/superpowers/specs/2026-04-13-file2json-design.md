# file2json 설계 문서

**작성일:** 2026-04-13  
**상태:** 승인됨  
**범위:** 사내 문서(docx/xlsx/pptx/pdf)에서 텍스트를 추출하여 RAG용 JSON으로 변환하는 Streamlit 앱

---

## 1. 개요

폐쇄망(사내 로컬 PC) 환경에서 동작하는 문서 변환 도구. VS Code 파일 탐색기에서 `files/` 폴더로 드래그&드롭한 문서를 읽어, 고정 글자 수 청킹 방식으로 분할한 뒤 RAG 적재에 적합한 JSON 파일로 변환한다.

---

## 2. 프로젝트 구조

```
file2json/
├── app.py              # Streamlit UI 진입점
├── converter.py        # 문서 텍스트 추출 + 청킹 로직
├── config.yaml         # 설정값 (chunk_size, overlap, 경로)
├── requirements.txt    # 의존성 목록
├── files/              # 입력 문서 드롭 폴더
└── output/             # 변환된 JSON 저장 폴더
```

---

## 3. 지원 파일 형식 및 라이브러리

| 형식 | 라이브러리 |
|------|-----------|
| `.docx` | `python-docx` |
| `.xlsx` / `.xls` | `openpyxl` + `xlrd` |
| `.pptx` | `python-pptx` |
| `.pdf` | `pdfplumber` |

---

## 4. 설정 파일 (config.yaml)

```yaml
chunking:
  chunk_size: 500      # 청크당 최대 글자 수
  overlap: 50          # 앞뒤 청크 간 겹치는 글자 수

paths:
  input_dir: ./files
  output_dir: ./output
```

---

## 5. 데이터 흐름

```
files/ 폴더 스캔
    → 파일 형식별 텍스트 추출
    → 전체 텍스트를 chunk_size 단위로 분할 (overlap 포함)
    → 각 chunk를 JSON 객체로 변환
    → output/{파일명}.json 저장
```

---

## 6. JSON 출력 형식

파일 1개당 `.json` 파일 1개 생성.

```json
{
  "source": "사내보고서.pdf",
  "file_type": "pdf",
  "file_size_kb": 1240,
  "created_at": "2024-03-15T09:30:00",
  "converted_at": "2025-04-13T10:00:00",
  "author": "홍길동",
  "title": "2024 1분기 실적 보고서",
  "language": "ko",
  "total_chars": 6000,
  "total_chunks": 12,
  "chunks": [
    {
      "chunk_id": 0,
      "text": "이 보고서는 2024년 1분기 실적을...",
      "char_start": 0,
      "char_end": 500,
      "page": 1,
      "position": "first"
    },
    {
      "chunk_id": 1,
      "text": "...분기 실적을 바탕으로 2분기 전략을...",
      "char_start": 450,
      "char_end": 950,
      "page": 2,
      "position": "middle"
    }
  ]
}
```

### 메타데이터 상세

| 필드 | 설명 | 비고 |
|------|------|------|
| `source` | 원본 파일명 | 필수 |
| `file_type` | 파일 확장자 | 필수 |
| `file_size_kb` | 파일 크기(KB) | 필수 |
| `created_at` | 파일 생성일시 | OS 파일 속성에서 추출 |
| `converted_at` | 변환 실행 시각 | 변환 시 자동 기록 |
| `author` | 문서 작성자 | docx/pptx 속성, 없으면 `null` |
| `title` | 문서 제목 | docx/pptx 속성, 없으면 `null` |
| `language` | 언어 코드 | 기본값 `"ko"` (config에서 설정 가능) |
| `total_chars` | 전체 글자 수 | 필수 |
| `total_chunks` | 전체 청크 수 | 필수 |
| `chunk_id` | 청크 순번 (0-based) | 필수 |
| `text` | 청크 텍스트 | 필수 |
| `char_start` | 원문 내 시작 위치 | 필수 |
| `char_end` | 원문 내 끝 위치 | 필수 |
| `page` | 페이지/슬라이드 번호 | PDF/PPT만, 나머지는 `null` |
| `position` | 청크 위치 (first/middle/last) | 필수 |

---

## 7. Streamlit UI 구성

### 화면 레이아웃

```
┌─────────────────────────────────────────────┐
│  📄 file2json 문서 변환기                    │
├─────────────────────────────────────────────┤
│  [설정]                                      │
│  chunk_size: [500] overlap: [50]             │
│                                             │
│  [files/ 폴더 현황]                          │
│  ┌─────────────────────────────────────┐    │
│  │ 파일명          형식   크기   상태   │    │
│  │ 사내보고서.pdf  PDF   1.2MB  대기중 │    │
│  │ 실적표.xlsx    XLSX   340KB  대기중 │    │
│  └─────────────────────────────────────┘    │
│                                             │
│  [🔄 전체 변환 시작]  [✅ 선택 파일만 변환]  │
│                                             │
│  [변환 결과 로그]                            │
│  ✅ 사내보고서.pdf → 12 chunks 완료          │
│  ❌ 실적표.xlsx → 오류: 암호화된 파일        │
└─────────────────────────────────────────────┘
```

### UI 동작 규칙

- 앱 시작 시 `files/` 폴더 자동 스캔하여 파일 목록 표시
- `[🔄 새로고침]` 버튼으로 새로 드롭된 파일 반영
- 이미 변환된 파일(output에 .json 존재)은 `완료` 상태로 표시, 강제 재변환 옵션 제공
- 변환 중 진행률 표시바 및 실시간 로그 출력
- 변환 실패 시 오류 메시지를 로그에 표시하고 다음 파일로 계속 진행

---

## 8. 환경 및 실행 방법

- **OS:** Windows 10/11 (폐쇄망 로컬 PC)
- **Python:** 3.10 이상, `venv` 가상환경 사용
- **실행:**
  ```bash
  python -m venv .venv
  .venv\Scripts\activate
  pip install -r requirements.txt
  streamlit run app.py
  ```

---

## 9. 오류 처리 방침

- 암호화된 파일: 오류 로그 출력 후 건너뜀
- 텍스트 추출 실패 (스캔 PDF 등): 오류 로그 출력 후 건너뜀
- 빈 파일 또는 텍스트 없는 파일: 경고 로그 출력 후 건너뜀
- 지원하지 않는 확장자: UI에서 비활성(회색) 표시

---

## 10. 범위 외 (Out of Scope)

- OCR (스캔 이미지 PDF 텍스트 인식) — 별도 도구 필요
- 표(table) 구조 보존 — 텍스트만 추출
- 첨부 이미지 추출
- json2qdrant 적재 (별도 서브시스템)
- Chatbot UI (별도 서브시스템)
