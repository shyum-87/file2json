# file2json

문서 파일(DOCX, PPTX, XLSX, PDF)을 청크 단위 JSON으로 변환하는 Streamlit 기반 도구입니다. 한국어/중국어/영어 자동 감지와 한/중 UI 전환을 지원합니다.

## 기능

- **지원 포맷**: `.docx`, `.pptx`, `.xlsx`, `.pdf`
- **청킹**: 글자 수 기반 분할 + overlap
- **언어 자동 감지**: `langdetect`로 ko/zh/en 판별
- **Streamlit UI**: 파일 목록, 선택/전체 변환, 진행률, 로그
- **UI 다국어 토글**: 사이드바에서 🇰🇷 한국어 / 🇨🇳 中文 전환, 선택은 `config.yaml`에 영구 저장
- **JSON 출력**: 파일명/메타데이터/청크 배열, UTF-8 그대로 저장

## 설치

```bash
git clone https://github.com/shyum-87/file2json.git
cd file2json
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

## 실행

```bash
streamlit run app.py
```

1. `files/` 폴더에 변환할 문서를 넣습니다.
2. 브라우저에서 열린 UI에서 파일을 선택하고 **전체 변환** 또는 **선택 파일만 변환**을 누릅니다.
3. 결과는 `output/<파일명>.json`에 저장됩니다.

## 설정 (`config.yaml`)

```yaml
chunking:
  chunk_size: 500   # 청크당 글자 수
  overlap: 50       # 청크 간 중첩 글자 수
document:
  default_language: ko
paths:
  input_dir: ./files
  output_dir: ./output
ui:
  language: ko      # ko | zh
```

`chunk_size`, `overlap`은 UI 설정 패널에서도 변경·저장할 수 있고, `ui.language`는 사이드바 언어 토글로 변경됩니다.

## 프로젝트 구조

```
file2json/
├── app.py              # Streamlit UI
├── converter.py        # 추출/청킹/저장 파이프라인
├── i18n.py             # UI 번역(ko/zh)
├── config.yaml
├── requirements.txt
├── files/              # 입력 문서 (gitignore)
├── output/             # 변환 결과 JSON (gitignore)
├── tests/
└── docs/superpowers/specs/
```

## 테스트

```bash
python -m pytest tests/ -q
```
