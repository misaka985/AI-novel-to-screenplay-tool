"""
人物台词导出模块：提取指定角色的所有台词并导出为文件
"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn


def _set_font(run, font_name):
    """统一设置 Run 的字体"""
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
    run._element.rPr.rFonts.set(qn('w:hAnsi'), font_name)
    run._element.rPr.rFonts.set(qn('w:ascii'), font_name)
    run._element.rPr.rFonts.set(qn('w:cs'), font_name)


def _set_style_font(font_obj, font_name):
    """统一设置 Style Font 的字体"""
    font_obj.name = font_name
    rPr = font_obj.element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn('w:eastAsia'), font_name)
    rFonts.set(qn('w:hAnsi'), font_name)
    rFonts.set(qn('w:ascii'), font_name)
    rFonts.set(qn('w:cs'), font_name)


def extract_character_lines(screenplay: dict, character_name: str) -> list[dict]:
    """
    从剧本数据中提取指定角色的所有台词。
    返回包含台词信息和上下文位置的列表。
    """
    lines = []
    acts = screenplay.get("acts", [])

    for act in acts:
        act_number = act.get("act_number", 1)
        act_title = act.get("title", "")
        scenes = act.get("scenes", [])

        for scene in scenes:
            scene_number = scene.get("scene_number", 1)
            location = scene.get("location", "未指定")
            time = scene.get("time", "")
            events = scene.get("events", [])

            for event in events:
                event_type = event.get("type", "")
                char = event.get("character", "")
                # 新格式：line/parenthetical；兼容旧格式：content/direction
                content = event.get("line", "") or event.get("content", "")
                direction = event.get("parenthetical", "") or event.get("direction", "")

                # 只提取 dialogue 类型的事件
                if event_type == "dialogue":
                    if char == character_name:
                        lines.append({
                            "act_number": act_number,
                            "act_title": act_title,
                            "scene_number": scene_number,
                            "location": location,
                            "time": time,
                            "type": event_type,
                            "content": content,
                            "direction": direction,
                        })

    return lines


def export_character_lines_txt(
    screenplay: dict,
    character_name: str,
    output_path: str,
) -> str:
    """导出角色台词为 TXT 文件"""
    lines = extract_character_lines(screenplay, character_name)
    metadata = screenplay.get("metadata", {})
    title = metadata.get("title", "未命名剧本")

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as f:
        f.write(f"{title} — {character_name} 台词集\n")
        f.write("=" * 50 + "\n\n")

        if not lines:
            f.write(f"（该角色在剧本中没有台词）\n")
        else:
            current_act = 0
            for line in lines:
                if line["act_number"] != current_act:
                    current_act = line["act_number"]
                    f.write(f"\n{'─' * 40}\n")
                    f.write(f"第{current_act}幕 {line['act_title']}\n")
                    f.write(f"{'─' * 40}\n\n")

                f.write(f"【场景 {line['scene_number']} — {line['location']} / {line['time']}】\n")
                if line["direction"]:
                    f.write(f"（{line['direction']}）\n")
                f.write(f"{line['content']}\n\n")

    return str(path)


def export_character_lines_docx(
    screenplay: dict,
    character_name: str,
    output_path: str,
) -> str:
    """导出角色台词为 DOCX 文件"""
    DEFAULT_FONT = '宋体'
    lines = extract_character_lines(screenplay, character_name)
    metadata = screenplay.get("metadata", {})
    title = metadata.get("title", "未命名剧本")

    doc = Document()

    # 设置默认样式
    default_style = doc.styles['Normal']
    default_style.font.size = Pt(11)
    _set_style_font(default_style.font, DEFAULT_FONT)
    default_style.paragraph_format.line_spacing = 1.5

    # 页面设置
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(3)
        section.right_margin = Cm(2.5)

    # 标题
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(f"{title} — {character_name} 台词集")
    run.font.size = Pt(18)
    run.font.bold = True
    _set_font(run, DEFAULT_FONT)

    doc.add_paragraph()

    if not lines:
        p = doc.add_paragraph("（该角色在剧本中没有台词）")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            _set_font(run, DEFAULT_FONT)
    else:
        current_act = 0
        for line in lines:
            # 幕分隔
            if line["act_number"] != current_act:
                current_act = line["act_number"]
                doc.add_paragraph()
                heading = doc.add_heading(f"第{current_act}幕  {line['act_title']}", level=2)
                for run in heading.runs:
                    _set_font(run, DEFAULT_FONT)

            # 场景信息
            p = doc.add_paragraph()
            run = p.add_run(f"场景 {line['scene_number']}  —  {line['location']} / {line['time']}")
            run.font.size = Pt(10)
            run.font.bold = True
            _set_font(run, DEFAULT_FONT)

            # 表演指导
            if line["direction"]:
                p = doc.add_paragraph()
                run = p.add_run(f"（{line['direction']}）")
                run.font.size = Pt(10)
                run.font.italic = True
                _set_font(run, DEFAULT_FONT)

            # 台词
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1.5)
            run = p.add_run(line["content"])
            run.font.size = Pt(11)
            _set_font(run, DEFAULT_FONT)

    # 保存
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))
    return str(path)
