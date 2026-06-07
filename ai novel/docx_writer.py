"""
Word 文档生成模块：将结构化剧本数据输出为专业排版的 Word 文档
"""
from pathlib import Path

from docx import Document
from docx.shared import Pt, Cm, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE

from yaml_writer import format_screenplay_yaml


def create_screenplay_docx(screenplay: dict, output_path: str) -> str:
    """
    将剧本数据生成为格式化的 Word 文档。
    参照专业剧本排版规范，易于阅读和打印。
    """
    formatted = format_screenplay_yaml(screenplay)
    data = formatted["screenplay"]

    doc = Document()

    # 设置页面边距
    sections = doc.sections
    for section in sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(3)
        section.right_margin = Cm(2.5)

    # 设置自定义样式
    _setup_styles(doc)

    # ===== 封面页 =====
    metadata = data.get("metadata", {})
    _add_cover_page(doc, metadata)

    # ===== 角色表 =====
    characters = data.get("characters", [])
    if characters:
        _add_character_list(doc, characters)

    # ===== 正文：幕和场景 =====
    acts = data.get("acts", [])
    for act in acts:
        _add_act(doc, act)

    # 保存
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))
    return str(path)


def _setup_styles(doc):
    """设置文档自定义样式"""
    styles = doc.styles

    # 统一字体为宋体（剧本标准字体）
    DEFAULT_FONT = '宋体'

    # 场景标题样式
    if 'SceneHeading' not in [s.name for s in styles]:
        style = styles.add_style('SceneHeading', WD_STYLE_TYPE.PARAGRAPH)
        style.font.bold = True
        style.font.size = Pt(12)
        style.font.name = DEFAULT_FONT
        style.paragraph_format.space_before = Pt(18)
        style.paragraph_format.space_after = Pt(6)

    # 角色名样式
    if 'CharacterName' not in [s.name for s in styles]:
        style = styles.add_style('CharacterName', WD_STYLE_TYPE.PARAGRAPH)
        style.font.bold = True
        style.font.size = Pt(11)
        style.font.name = DEFAULT_FONT
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(2)

    # 对白样式
    if 'Dialogue' not in [s.name for s in styles]:
        style = styles.add_style('Dialogue', WD_STYLE_TYPE.PARAGRAPH)
        style.font.size = Pt(11)
        style.font.name = DEFAULT_FONT
        style.paragraph_format.left_indent = Cm(2.5)
        style.paragraph_format.right_indent = Cm(2.5)
        style.paragraph_format.space_after = Pt(4)

    # 舞台指示样式
    if 'Direction' not in [s.name for s in styles]:
        style = styles.add_style('Direction', WD_STYLE_TYPE.PARAGRAPH)
        style.font.size = Pt(10)
        style.font.italic = True
        style.font.name = DEFAULT_FONT
        style.font.color.rgb = RGBColor(100, 100, 100)
        style.paragraph_format.left_indent = Cm(3)
        style.paragraph_format.space_after = Pt(2)

    # 动作描述样式
    if 'Action' not in [s.name for s in styles]:
        style = styles.add_style('Action', WD_STYLE_TYPE.PARAGRAPH)
        style.font.size = Pt(11)
        style.font.name = DEFAULT_FONT
        style.paragraph_format.space_before = Pt(6)
        style.paragraph_format.space_after = Pt(6)

    # 转场样式
    if 'Transition' not in [s.name for s in styles]:
        style = styles.add_style('Transition', WD_STYLE_TYPE.PARAGRAPH)
        style.font.bold = True
        style.font.size = Pt(10)
        style.font.name = DEFAULT_FONT
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(12)


def _add_cover_page(doc, metadata):
    """添加封面页"""
    DEFAULT_FONT = '宋体'
    
    # 空行留白
    for _ in range(6):
        doc.add_paragraph()

    # 标题
    title = metadata.get("title", "未命名剧本")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(title)
    run.font.size = Pt(28)
    run.font.bold = True
    run.font.name = DEFAULT_FONT

    # 空行
    doc.add_paragraph()

    # 类型和基调
    genre = metadata.get("genre", "")
    tone = metadata.get("tone", "")
    if genre or tone:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        info_parts = []
        if genre:
            info_parts.append(f"类型：{genre}")
        if tone:
            info_parts.append(f"基调：{tone}")
        run = p.add_run(" | ".join(info_parts))
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor(120, 120, 120)

    # 空行
    doc.add_paragraph()

    # 梗概 / logline
    logline = metadata.get("logline", "") or metadata.get("synopsis", "")
    if logline:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(logline)
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor(80, 80, 80)

    # 底部信息
    for _ in range(4):
        doc.add_paragraph()

    author = metadata.get("author", "")
    if author:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(f"原作者：{author}")
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(150, 150, 150)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("由 AI 小说转剧本工具生成")
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(180, 180, 180)

    # 分页
    doc.add_page_break()


def _add_character_list(doc, characters):
    """添加角色表页"""
    doc.add_heading('角色表', level=1)
    doc.add_paragraph()

    # 创建角色表格
    # 列：角色名 | 定位 | 描述 | 关系
    table = doc.add_table(rows=1, cols=4)
    table.style = 'Light Grid Accent 1'

    # 表头
    header_cells = table.rows[0].cells
    header_cells[0].text = '角色'
    header_cells[1].text = '定位'
    header_cells[2].text = '描述'
    header_cells[3].text = '关系'

    # 设置表头加粗
    for cell in header_cells:
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = Pt(10)

    # 填入角色数据
    for char in characters:
        row = table.add_row()
        row.cells[0].text = char.get("name", "")
        row.cells[1].text = char.get("role", "")
        row.cells[2].text = char.get("description", "")
        relationships = char.get("relationships", [])
        row.cells[3].text = "、".join(relationships) if relationships else ""

    doc.add_paragraph()
    doc.add_page_break()


def _add_act(doc, act):
    """添加一幕内容"""
    act_number = act.get("act_number", 1)
    act_title = act.get("title", f"第 {act_number} 幕")

    # 幕标题
    heading = doc.add_heading(f"第 {act_number} 幕  {act_title}", level=1)

    # 场景
    scenes = act.get("scenes", [])
    for scene in scenes:
        _add_scene(doc, scene)


def _add_scene(doc, scene):
    """添加单个场景"""
    scene_num = scene.get("scene_number", "")
    location = scene.get("location", "未指定")
    interior_exterior = scene.get("interior_exterior", "")
    time = scene.get("time", "日")
    time_note = scene.get("time_note", "")
    setting = scene.get("setting", "")

    # 场景头：【内景/外景】 地点 - 时间
    ie_prefix = f"【{interior_exterior}】 " if interior_exterior else ""
    slug_line = f"场景 {scene_num}  {ie_prefix}{location} — {time}"
    if time_note:
        slug_line += f"（{time_note}）"

    try:
        p = doc.add_paragraph(slug_line, style='SceneHeading')
    except KeyError:
        p = doc.add_paragraph()
        run = p.add_run(slug_line)
        run.font.bold = True
        run.font.size = Pt(12)
        p.paragraph_format.space_before = Pt(18)

    # 布景说明
    if setting:
        try:
            doc.add_paragraph(setting, style='Action')
        except KeyError:
            p = doc.add_paragraph(setting)
            p.paragraph_format.space_after = Pt(6)

    # 来源章节
    source_chapter = scene.get("source_chapter", "")
    if source_chapter:
        p = doc.add_paragraph()
        run = p.add_run(f"——改编自「{source_chapter}」")
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(150, 150, 150)
        run.font.italic = True

    # 事件
    events = scene.get("events", [])
    for event in events:
        _add_event(doc, event)

    # generation_notes
    notes = scene.get("generation_notes", [])
    if notes:
        doc.add_paragraph()
        for note in notes:
            p = doc.add_paragraph()
            run = p.add_run(f"【复核建议】{note}")
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(120, 120, 120)
            run.font.italic = True


def _add_event(doc, event):
    """添加单个事件（action / dialogue）"""
    event_type = event.get("type", "action")

    if event_type == "dialogue":
        character = event.get("character", "")
        line = event.get("line", "") or event.get("content", "")
        parenthetical = event.get("parenthetical", "") or event.get("direction", "")

        # 角色名（居中，加粗）
        try:
            doc.add_paragraph(character, style='CharacterName')
        except KeyError:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(character)
            run.font.bold = True

        # 表演提示（如有）
        if parenthetical:
            try:
                doc.add_paragraph(f"（{parenthetical}）", style='Direction')
            except KeyError:
                p = doc.add_paragraph(f"  （{parenthetical}）")
                p.paragraph_format.left_indent = Cm(3)
                for r in p.runs:
                    r.font.italic = True
                    r.font.size = Pt(10)

        # 台词
        try:
            doc.add_paragraph(line, style='Dialogue')
        except KeyError:
            p = doc.add_paragraph(line)
            p.paragraph_format.left_indent = Cm(2.5)
            p.paragraph_format.right_indent = Cm(2.5)

    elif event_type == "action":
        # 动作描述：取 actions 数组或旧格式的 content
        actions = event.get("actions", [])
        if actions:
            for action_text in actions:
                try:
                    doc.add_paragraph(action_text, style='Action')
                except KeyError:
                    doc.add_paragraph(action_text)
        else:
            # 兼容旧格式
            character = event.get("character", "")
            content = event.get("content", "")
            action_text = f"{character}  {content}" if character else content
            if action_text:
                try:
                    doc.add_paragraph(action_text, style='Action')
                except KeyError:
                    doc.add_paragraph(action_text)
