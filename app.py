# app.py
import streamlit as st
import yaml
from pathlib import Path
from converter import convert_file, save_json, load_config, EXTRACTORS

SUPPORTED_EXTENSIONS = set(EXTRACTORS.keys())

st.set_page_config(page_title="file2json 문서 변환기", layout="wide")
st.title("📄 file2json 문서 변환기")

# 설정 로드
config = load_config()
input_dir = Path(config["paths"]["input_dir"])
output_dir = Path(config["paths"]["output_dir"])
input_dir.mkdir(exist_ok=True)
output_dir.mkdir(exist_ok=True)

# 설정 패널
with st.expander("⚙️ 설정", expanded=False):
    chunk_size = st.number_input(
        "chunk_size (글자 수)", min_value=100, max_value=2000,
        value=config["chunking"]["chunk_size"], step=50
    )
    overlap = st.number_input(
        "overlap (글자 수)", min_value=0, max_value=200,
        value=config["chunking"]["overlap"], step=10
    )
    if st.button("설정 저장"):
        config["chunking"]["chunk_size"] = int(chunk_size)
        config["chunking"]["overlap"] = int(overlap)
        with open("config.yaml", "w", encoding="utf-8") as f:
            yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
        st.success("config.yaml에 저장되었습니다.")

# 파일 목록 헤더
col_title, col_refresh = st.columns([5, 1])
with col_title:
    st.subheader("files/ 폴더 현황")
with col_refresh:
    if st.button("🔄 새로고침"):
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
    st.info("files/ 폴더에 변환할 파일이 없습니다. VS Code에서 파일을 드래그&드롭하세요.")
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
    h1.markdown("**선택**")
    h2.markdown("**파일명**")
    h3.markdown("**형식**")
    h4.markdown("**크기**")
    h5.markdown("**상태**")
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
                st.success("완료")
            else:
                st.warning("대기중")

    if unsupported_files:
        st.caption(f"지원하지 않는 파일 {len(unsupported_files)}개는 목록에서 제외됨 ({', '.join(f.suffix for f in unsupported_files)})")

    st.divider()

    # 변환 옵션
    opt_col1, opt_col2, opt_col3 = st.columns(3)
    with opt_col1:
        convert_all = st.button("🔄 전체 변환 시작", use_container_width=True)
    with opt_col2:
        convert_selected = st.button("✅ 선택 파일만 변환", use_container_width=True)
    with opt_col3:
        force_reconvert = st.checkbox("완료된 파일도 재변환", value=False)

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
        st.subheader("변환 결과 로그")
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
                logs.append(f"✅ {file_path.name} → {data['total_chunks']} chunks 완료")
            except Exception as e:
                logs.append(f"❌ {file_path.name} → 오류: {e}")

            progress_bar.progress((i + 1) / len(files_to_convert))
            log_placeholder.text("\n".join(logs))

        st.success(f"변환 완료! ({len(files_to_convert)}개 처리)")
        st.rerun()
