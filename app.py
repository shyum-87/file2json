# app.py
import streamlit as st
import yaml
from pathlib import Path
from converter import convert_file, save_json, load_config, EXTRACTORS
from i18n import t, LANGUAGE_LABELS

SUPPORTED_EXTENSIONS = set(EXTRACTORS.keys())

# 설정 로드
config = load_config()
input_dir = Path(config["paths"]["input_dir"])
output_dir = Path(config["paths"]["output_dir"])
input_dir.mkdir(exist_ok=True)
output_dir.mkdir(exist_ok=True)

# 언어 상태 초기화
default_lang = (config.get("ui") or {}).get("language", "ko")
if default_lang not in LANGUAGE_LABELS:
    default_lang = "ko"
if "lang" not in st.session_state:
    st.session_state["lang"] = default_lang
lang = st.session_state["lang"]

st.set_page_config(page_title=t("app.page_title", lang), layout="wide")

# 사이드바 언어 토글
selected_lang = st.sidebar.radio(
    t("app.language_label", lang),
    options=list(LANGUAGE_LABELS.keys()),
    format_func=lambda x: LANGUAGE_LABELS[x],
    index=list(LANGUAGE_LABELS.keys()).index(lang),
    key="lang_radio",
)
if selected_lang != lang:
    st.session_state["lang"] = selected_lang
    config.setdefault("ui", {})["language"] = selected_lang
    with open("config.yaml", "w", encoding="utf-8") as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
    st.rerun()

st.title(t("app.title", lang))

# 설정 패널
with st.expander(t("settings.header", lang), expanded=False):
    chunk_size = st.number_input(
        t("settings.chunk_size", lang), min_value=100, max_value=2000,
        value=config["chunking"]["chunk_size"], step=50
    )
    overlap = st.number_input(
        t("settings.overlap", lang), min_value=0, max_value=200,
        value=config["chunking"]["overlap"], step=10
    )
    if st.button(t("settings.save_button", lang)):
        config["chunking"]["chunk_size"] = int(chunk_size)
        config["chunking"]["overlap"] = int(overlap)
        with open("config.yaml", "w", encoding="utf-8") as f:
            yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
        st.success(t("settings.saved_toast", lang))

# 파일 목록 헤더
col_title, col_refresh = st.columns([5, 1])
with col_title:
    st.subheader(t("files.header", lang))
with col_refresh:
    if st.button(t("files.refresh", lang)):
        st.rerun()

# 파일 스캔
supported_files = sorted(
    f for f in input_dir.iterdir()
    if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
)
unsupported_files = [
    f for f in input_dir.iterdir()
    if f.is_file() and f.suffix.lower() not in SUPPORTED_EXTENSIONS and not f.name.startswith(".")
]

if not supported_files:
    st.info(t("files.empty", lang))
else:
    # 파일별 상태 계산
    file_rows = []
    for f in supported_files:
        output_json = output_dir / f"{f.stem}.json"
        already_done = output_json.exists()
        file_rows.append({
            "file": f,
            "name": f.name,
            "type": f.suffix.upper().lstrip("."),
            "size": f"{f.stat().st_size / 1024:.1f} KB",
            "done": already_done,
        })

    # 헤더 행
    h1, h2, h3, h4, h5 = st.columns([0.5, 3.5, 1, 1.5, 1.5])
    h1.markdown(f"**{t('files.col_select', lang)}**")
    h2.markdown(f"**{t('files.col_name', lang)}**")
    h3.markdown(f"**{t('files.col_type', lang)}**")
    h4.markdown(f"**{t('files.col_size', lang)}**")
    h5.markdown(f"**{t('files.col_status', lang)}**")
    st.divider()

    selections = {}
    for row in file_rows:
        c1, c2, c3, c4, c5 = st.columns([0.5, 3.5, 1, 1.5, 1.5])
        with c1:
            selections[row["name"]] = st.checkbox(
                "", value=not row["done"], key=f"sel_{row['name']}"
            )
        with c2:
            st.text(row["name"])
        with c3:
            st.text(row["type"])
        with c4:
            st.text(row["size"])
        with c5:
            if row["done"]:
                st.success(t("files.status_done", lang))
            else:
                st.warning(t("files.status_pending", lang))

    if unsupported_files:
        st.caption(t(
            "files.unsupported_caption", lang,
            n=len(unsupported_files),
            exts=", ".join(f.suffix for f in unsupported_files),
        ))

    st.divider()

    # 변환 옵션
    opt_col1, opt_col2, opt_col3 = st.columns(3)
    with opt_col1:
        convert_all = st.button(t("convert.all_button", lang), use_container_width=True)
    with opt_col2:
        convert_selected = st.button(t("convert.selected_button", lang), use_container_width=True)
    with opt_col3:
        force_reconvert = st.checkbox(t("convert.force_checkbox", lang), value=False)

    # 변환 대상 결정
    files_to_convert = []
    if convert_all:
        files_to_convert = [
            row["file"] for row in file_rows
            if force_reconvert or not row["done"]
        ]
    elif convert_selected:
        files_to_convert = [
            row["file"] for row in file_rows
            if selections.get(row["name"]) and (force_reconvert or not row["done"])
        ]

    # 변환 실행
    if files_to_convert:
        st.subheader(t("log.header", lang))
        progress_bar = st.progress(0)
        log_placeholder = st.empty()
        logs = []

        runtime_config = load_config()
        runtime_config["chunking"]["chunk_size"] = int(chunk_size)
        runtime_config["chunking"]["overlap"] = int(overlap)

        for i, file_path in enumerate(files_to_convert):
            try:
                data = convert_file(file_path, runtime_config)
                save_json(data, output_dir)
                logs.append(t("log.success", lang, name=file_path.name, n=data["total_chunks"]))
            except Exception as e:
                logs.append(t("log.error", lang, name=file_path.name, error=str(e)))

            progress_bar.progress((i + 1) / len(files_to_convert))
            log_placeholder.text("\n".join(logs))

        st.success(t("log.done_toast", lang, n=len(files_to_convert)))
        st.rerun()
