# i18n.py
from typing import Literal

Lang = Literal["ko", "zh"]

TRANSLATIONS: dict[str, dict[str, str]] = {
    "ko": {
        "app.page_title": "file2json 문서 변환기",
        "app.title": "📄 file2json 문서 변환기",
        "app.language_label": "언어",
        "settings.header": "⚙️ 설정",
        "settings.chunk_size": "chunk_size (글자 수)",
        "settings.overlap": "overlap (글자 수)",
        "settings.save_button": "설정 저장",
        "settings.saved_toast": "config.yaml에 저장되었습니다.",
        "files.header": "files/ 폴더 현황",
        "files.refresh": "🔄 새로고침",
        "files.empty": "files/ 폴더에 변환할 파일이 없습니다. VS Code에서 파일을 드래그&드롭하세요.",
        "files.col_select": "선택",
        "files.col_name": "파일명",
        "files.col_type": "형식",
        "files.col_size": "크기",
        "files.col_status": "상태",
        "files.status_done": "완료",
        "files.status_pending": "대기중",
        "files.unsupported_caption": "지원하지 않는 파일 {n}개는 목록에서 제외됨 ({exts})",
        "convert.all_button": "🔄 전체 변환 시작",
        "convert.selected_button": "✅ 선택 파일만 변환",
        "convert.force_checkbox": "완료된 파일도 재변환",
        "log.header": "변환 결과 로그",
        "log.success": "✅ {name} → {n} chunks 완료",
        "log.error": "❌ {name} → 오류: {error}",
        "log.done_toast": "변환 완료! ({n}개 처리)",
    },
    "zh": {
        "app.page_title": "file2json 文档转换器",
        "app.title": "📄 file2json 文档转换器",
        "app.language_label": "语言",
        "settings.header": "⚙️ 设置",
        "settings.chunk_size": "chunk_size (字符数)",
        "settings.overlap": "overlap (字符数)",
        "settings.save_button": "保存设置",
        "settings.saved_toast": "已保存到 config.yaml。",
        "files.header": "files/ 文件夹状态",
        "files.refresh": "🔄 刷新",
        "files.empty": "files/ 文件夹中没有可转换的文件。请在 VS Code 中拖放文件。",
        "files.col_select": "选择",
        "files.col_name": "文件名",
        "files.col_type": "类型",
        "files.col_size": "大小",
        "files.col_status": "状态",
        "files.status_done": "已完成",
        "files.status_pending": "等待中",
        "files.unsupported_caption": "{n} 个不支持的文件已从列表中排除 ({exts})",
        "convert.all_button": "🔄 开始全部转换",
        "convert.selected_button": "✅ 仅转换所选文件",
        "convert.force_checkbox": "重新转换已完成的文件",
        "log.header": "转换结果日志",
        "log.success": "✅ {name} → {n} 个 chunks 完成",
        "log.error": "❌ {name} → 错误: {error}",
        "log.done_toast": "转换完成！(处理 {n} 个)",
    },
}

LANGUAGE_LABELS = {"ko": "🇰🇷 한국어", "zh": "🇨🇳 中文"}


def t(key: str, lang: str, **kwargs) -> str:
    table = TRANSLATIONS.get(lang) or TRANSLATIONS["ko"]
    value = table.get(key) or TRANSLATIONS["ko"].get(key, key)
    if kwargs:
        return value.format(**kwargs)
    return value
