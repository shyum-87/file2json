# UI 한국어/중국어 토글 설계

- 작성일: 2026-04-14
- 대상: `app.py` (Streamlit UI)
- 범위: UI 문구 한/중 전환 + 선택값 영구 저장

## 목적

기존 Streamlit UI에 한국어/중국어 전환 토글을 추가해, 사용자가 언어를 선택하면 화면 전체의 문구가 즉시 전환되고 앱 재시작 후에도 마지막 선택이 유지되도록 한다.

## 범위

- **포함**: `app.py`에 노출되는 모든 정적 UI 문자열(제목, 라벨, 버튼, 상태 메시지, 로그 포맷)의 한국어/중국어 번역 및 전환.
- **제외**:
  - 변환 결과 JSON 내용의 번역 (원문 추출이므로 무관)
  - `config.yaml`의 `document.default_language` (문서 처리 언어, UI 언어와 독립)
  - 한국어/중국어 외 추가 언어

## 아키텍처

### 신규 파일: `i18n.py`

```
TRANSLATIONS = {
    "ko": { "app.title": "📄 file2json 문서 변환기", ... },
    "zh": { "app.title": "📄 file2json 文档转换器", ... },
}

def t(key: str, lang: str) -> str:
    return TRANSLATIONS.get(lang, {}).get(key, TRANSLATIONS["ko"].get(key, key))
```

- 키 네임스페이스: `app.*`, `settings.*`, `files.*`, `convert.*`, `log.*`
- 포맷 인자가 필요한 문자열(예: `"변환 완료! ({n}개 처리)"`)은 반환값에 `.format(**kwargs)`를 호출하도록 설계. `t(key, lang).format(n=3)` 형태.

### `config.yaml` 확장

```yaml
ui:
  language: ko  # ko | zh
```

- `load_config()`는 기존대로 사용. 키가 없을 경우 `ko`를 기본값으로 폴백.
- 언어 변경 시 `config.yaml`에 즉시 쓰기 (기존 "설정 저장" 버튼과 동일한 yaml.dump 패턴).

### `app.py` 변경

1. **초기화**: 앱 최상단에서 `config["ui"]["language"]`를 읽어 `st.session_state.setdefault("lang", ...)` 로 초기화.
2. **토글 UI**: 사이드바 상단에 라디오 버튼
   ```
   st.sidebar.radio(
       t("app.language_label", lang),
       options=["ko", "zh"],
       format_func=lambda x: {"ko": "🇰🇷 한국어", "zh": "🇨🇳 中文"}[x],
       key="lang_radio",
   )
   ```
   - 라디오 옵션 표시는 언어 중립(국기 + 자국어 표기)이므로 번역 불필요.
   - 선택이 `session_state["lang"]`과 다르면 → `config.yaml`에 저장 → `st.session_state["lang"]` 갱신 → `st.rerun()`.
3. **문구 치환**: 현재 하드코딩된 모든 한국어 리터럴을 `t("<key>", lang)` 호출로 교체.

## 번역 키 목록 (app.py 전수)

| Key | ko | zh |
|---|---|---|
| `app.page_title` | file2json 문서 변환기 | file2json 文档转换器 |
| `app.title` | 📄 file2json 문서 변환기 | 📄 file2json 文档转换器 |
| `app.language_label` | 언어 | 语言 |
| `settings.header` | ⚙️ 설정 | ⚙️ 设置 |
| `settings.chunk_size` | chunk_size (글자 수) | chunk_size (字符数) |
| `settings.overlap` | overlap (글자 수) | overlap (字符数) |
| `settings.save_button` | 설정 저장 | 保存设置 |
| `settings.saved_toast` | config.yaml에 저장되었습니다. | 已保存到 config.yaml。 |
| `files.header` | files/ 폴더 현황 | files/ 文件夹状态 |
| `files.refresh` | 🔄 새로고침 | 🔄 刷新 |
| `files.empty` | files/ 폴더에 변환할 파일이 없습니다. VS Code에서 파일을 드래그&드롭하세요. | files/ 文件夹中没有可转换的文件。请在 VS Code 中拖放文件。 |
| `files.col_select` | 선택 | 选择 |
| `files.col_name` | 파일명 | 文件名 |
| `files.col_type` | 형식 | 类型 |
| `files.col_size` | 크기 | 大小 |
| `files.col_status` | 상태 | 状态 |
| `files.status_done` | 완료 | 已完成 |
| `files.status_pending` | 대기중 | 等待中 |
| `files.unsupported_caption` | 지원하지 않는 파일 {n}개는 목록에서 제외됨 ({exts}) | {n} 个不支持的文件已从列表中排除 ({exts}) |
| `convert.all_button` | 🔄 전체 변환 시작 | 🔄 开始全部转换 |
| `convert.selected_button` | ✅ 선택 파일만 변환 | ✅ 仅转换所选文件 |
| `convert.force_checkbox` | 완료된 파일도 재변환 | 重新转换已完成的文件 |
| `log.header` | 변환 결과 로그 | 转换结果日志 |
| `log.success` | ✅ {name} → {n} chunks 완료 | ✅ {name} → {n} 个 chunks 完成 |
| `log.error` | ❌ {name} → 오류: {error} | ❌ {name} → 错误: {error} |
| `log.done_toast` | 변환 완료! ({n}개 처리) | 转换完成！(处理 {n} 个) |

## 테스트

`tests/test_i18n.py`:
- **키 셋 일치**: `TRANSLATIONS["ko"].keys() == TRANSLATIONS["zh"].keys()` — 누락 방지.
- **`t()` 동작**: 존재하는 키는 해당 언어 반환, 알 수 없는 언어는 `ko` 폴백, 알 수 없는 키는 키 자체 반환.
- **포맷 호환**: 포맷 인자가 있는 키(`log.success`, `log.error`, `log.done_toast`, `files.unsupported_caption`)는 양쪽 언어 모두 `.format(**kwargs)`가 동일한 인자로 성공해야 함.

## 수동 검증

1. 앱 실행 → 기본 한국어 UI 확인.
2. 사이드바에서 `🇨🇳 中文` 선택 → 페이지 전체 중국어로 전환됨.
3. 파일 하나 변환 → 로그/토스트도 중국어.
4. 앱 재시작 → 중국어 상태로 열림 (`config.yaml`에 `ui.language: zh` 저장 확인).
5. 다시 한국어로 전환 → 즉시 반영 및 `config.yaml` 갱신.

## 범위 외 (YAGNI)

- 추가 언어 (en, ja 등)
- 런타임 언어 파일 로딩(JSON/YAML) — 현 단계에서는 파이썬 딕셔너리로 충분
- 브라우저 로케일 자동 감지
