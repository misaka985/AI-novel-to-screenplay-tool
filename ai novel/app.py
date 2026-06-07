"""
Flask Web 后端：提供文件上传和剧本转换 API
"""
import os
import uuid
import json
import traceback
from pathlib import Path
from threading import Thread

from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
import yaml

from config import DEEPSEEK_API_KEY
from file_parser import extract_text_from_file
from novel_parser import parse_novel
from screenplay_converter import convert_novel, group_scenes_into_acts
from yaml_writer import write_yaml, format_screenplay_yaml, ChineseDumper
from docx_writer import create_screenplay_docx
from character_lines import extract_character_lines, export_character_lines_txt, export_character_lines_docx

app = Flask(__name__, static_folder='static')
CORS(app)

# 上传和输出目录
UPLOAD_DIR = Path('uploads').resolve()
OUTPUT_DIR = Path('output').resolve()
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# 任务状态存储（简易版，生产环境应使用 Redis 等）
tasks = {}


class TaskStatus:
    """任务状态管理"""

    def __init__(self, task_id: str):
        self.task_id = task_id
        self.status = "pending"  # pending, processing, completed, error
        self.progress = 0
        self.message = "等待处理..."
        self.result_file = None
        self.result_docx = None
        self.error = None
        self.details = {}
        self.characters = []  # 缓存角色列表，供台词导出使用

    def to_dict(self):
        return {
            "task_id": self.task_id,
            "status": self.status,
            "progress": self.progress,
            "message": self.message,
            "result_file": self.result_file,
            "result_docx": self.result_docx,
            "error": self.error,
            "details": self.details,
        }


def process_novel_task(task_id: str, file_path: str, original_name: str):
    """后台处理小说转换任务"""
    task = tasks[task_id]

    try:
        # 步骤 1：解析文件
        task.status = "processing"
        task.progress = 10
        task.message = "正在解析文件内容..."

        text = extract_text_from_file(file_path)
        if not text.strip():
            raise ValueError("文件内容为空")

        task.progress = 20
        task.message = "正在识别章节结构..."

        # 步骤 2：章节切分
        chapters = parse_novel(text)
        task.details["chapter_count"] = len(chapters)
        task.details["chapters"] = [ch.title for ch in chapters]
        task.progress = 30
        task.message = f"识别到 {len(chapters)} 个章节，开始 AI 转换..."

        # 步骤 3：调用 AI 转换
        # 使用修改版的转换流程，带进度回调
        from openai import OpenAI
        from prompts import (
            SYSTEM_PROMPT,
            CHARACTER_EXTRACTION_PROMPT,
            CHAPTER_CONVERSION_PROMPT,
            METADATA_PROMPT,
        )
        from config import BASE_URL, MODEL_NAME, MAX_TOKENS, TEMPERATURE

        client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=BASE_URL)

        def call_api(prompt, system=SYSTEM_PROMPT):
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=MAX_TOKENS,
                temperature=TEMPERATURE,
            )
            return response.choices[0].message.content.strip()

        def parse_json_resp(text):
            text = text.strip()
            if text.startswith("```json"):
                text = text[7:]
            elif text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                start = text.find('{')
                end = text.rfind('}')
                if start != -1 and end != -1:
                    return json.loads(text[start:end + 1])
                raise

        # 提取角色
        task.progress = 35
        task.message = "正在分析角色..."
        combined_text = "\n\n".join(
            f"【{ch.title}】\n{ch.content[:1500]}" for ch in chapters[:3]
        )
        prompt = CHARACTER_EXTRACTION_PROMPT.format(text=combined_text)
        resp = call_api(prompt)
        characters = parse_json_resp(resp).get("characters", [])
        task.details["character_count"] = len(characters)

        # 生成元数据
        task.progress = 45
        task.message = "正在生成剧本元数据..."
        main_chars = ", ".join(
            c["name"] for c in characters if c.get("role") == "主角"
        )
        if not main_chars:
            main_chars = ", ".join(c["name"] for c in characters[:3])
        summary = "\n".join(f"{ch.title}: {ch.content[:200]}..." for ch in chapters[:3])
        prompt = METADATA_PROMPT.format(
            chapter_count=len(chapters),
            main_characters=main_chars,
            summary=summary,
        )
        resp = call_api(prompt)
        metadata = parse_json_resp(resp)

        # 逐章转换
        all_scenes = []
        for i, chapter in enumerate(chapters):
            progress_per_chapter = 45 / len(chapters)
            task.progress = int(50 + i * progress_per_chapter)
            task.message = f"正在转换：{chapter.title}（{i+1}/{len(chapters)}）"

            characters_json = json.dumps(characters, ensure_ascii=False, indent=2)
            prompt = CHAPTER_CONVERSION_PROMPT.format(
                chapter_title=chapter.title,
                chapter_content=chapter.content,
                characters_json=characters_json,
            )
            resp = call_api(prompt)
            scenes = parse_json_resp(resp).get("scenes", [])
            for scene in scenes:
                scene["source_chapter"] = chapter.title
            all_scenes.extend(scenes)

        # 步骤 4：组装并输出 YAML
        task.progress = 95
        task.message = "正在生成 YAML 文件..."

        # 将场景分组为幕
        total_acts = metadata.get("total_acts", 3)
        acts = group_scenes_into_acts(all_scenes, total_acts)

        screenplay = {
            "metadata": {
                "title": metadata.get("title", "未命名剧本"),
                "author": metadata.get("author", "未知"),
                "genre": metadata.get("genre", "剧情"),
                "logline": metadata.get("logline", ""),
                "theme": metadata.get("theme", ""),
                "tone": metadata.get("tone", ""),
                "time_setting": metadata.get("time_setting", ""),
                "place_setting": metadata.get("place_setting", ""),
                "total_chapters_adapted": len(chapters),
            },
            "characters": characters,
            "acts": acts,
        }

        # 缓存角色列表
        task.characters = characters

        output_filename = f"{task_id}_screenplay.yaml"
        output_path = str(OUTPUT_DIR / output_filename)
        write_yaml(screenplay, output_path)

        # 同时生成 Word 文档
        docx_filename = f"{task_id}_screenplay.docx"
        docx_path = str(OUTPUT_DIR / docx_filename)
        create_screenplay_docx(screenplay, docx_path)

        task.progress = 100
        task.status = "completed"
        task.message = "转换完成！"
        task.result_file = output_filename
        task.result_docx = docx_filename
        task.details["scene_count"] = len(all_scenes)

    except Exception as e:
        task.status = "error"
        task.error = str(e)
        task.message = f"转换失败：{str(e)}"
        traceback.print_exc()

    finally:
        # 清理上传的临时文件
        try:
            os.remove(file_path)
        except OSError:
            pass


# ====== API 路由 ======

@app.route('/')
def index():
    """返回前端页面"""
    return send_from_directory('static', 'index.html')


@app.route('/api/upload', methods=['POST'])
def upload_file():
    """上传文件并开始转换"""
    if 'file' not in request.files:
        return jsonify({"error": "未选择文件"}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "文件名为空"}), 400

    # 检查文件扩展名
    ext = Path(file.filename).suffix.lower()
    allowed_exts = {'.txt', '.pdf', '.docx', '.doc'}
    if ext not in allowed_exts:
        return jsonify({
            "error": f"不支持的文件格式：{ext}",
            "supported": list(allowed_exts)
        }), 400

    # 检查 API Key
    if not DEEPSEEK_API_KEY:
        return jsonify({"error": "服务器未配置 API Key，请在 .env 中设置 DEEPSEEK_API_KEY"}), 500

    # 保存上传文件
    task_id = str(uuid.uuid4())[:8]
    save_filename = f"{task_id}{ext}"
    save_path = str(UPLOAD_DIR / save_filename)
    file.save(save_path)

    # 创建任务并启动后台处理
    task = TaskStatus(task_id)
    tasks[task_id] = task

    thread = Thread(
        target=process_novel_task,
        args=(task_id, save_path, file.filename),
        daemon=True,
    )
    thread.start()

    return jsonify({
        "task_id": task_id,
        "message": "文件上传成功，开始处理",
    })


@app.route('/api/status/<task_id>')
def get_status(task_id):
    """查询任务状态"""
    task = tasks.get(task_id)
    if not task:
        return jsonify({"error": "任务不存在"}), 404
    return jsonify(task.to_dict())


@app.route('/api/download/<task_id>')
def download_result(task_id):
    """下载 YAML 转换结果"""
    task = tasks.get(task_id)
    if not task:
        return jsonify({"error": "任务不存在"}), 404
    if task.status != "completed" or not task.result_file:
        return jsonify({"error": "任务未完成"}), 400

    return send_file(
        OUTPUT_DIR / task.result_file,
        as_attachment=True,
        download_name=task.result_file.replace(task_id + "_", ""),
    )


@app.route('/api/download_docx/<task_id>')
def download_docx(task_id):
    """下载 Word 文档"""
    task = tasks.get(task_id)
    if not task:
        return jsonify({"error": "任务不存在"}), 404
    if task.status != "completed" or not task.result_docx:
        return jsonify({"error": "任务未完成或 Word 文件未生成"}), 400

    return send_file(
        OUTPUT_DIR / task.result_docx,
        as_attachment=True,
        download_name="screenplay.docx",
    )


@app.route('/api/preview/<task_id>')
def preview_result(task_id):
    """预览 YAML 内容"""
    task = tasks.get(task_id)
    if not task:
        return jsonify({"error": "任务不存在"}), 404
    if task.status != "completed" or not task.result_file:
        return jsonify({"error": "任务未完成"}), 400

    file_path = OUTPUT_DIR / task.result_file
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    return jsonify({"content": content})


@app.route('/api/characters/<task_id>')
def get_characters(task_id):
    """获取剧本角色列表"""
    task = tasks.get(task_id)
    if not task:
        return jsonify({"error": "任务不存在"}), 404
    if task.status != "completed":
        return jsonify({"error": "任务未完成"}), 400

    # 从缓存的角色列表或 YAML 文件中读取
    if task.characters:
        characters = task.characters
    else:
        file_path = OUTPUT_DIR / task.result_file
        if not file_path.exists():
            return jsonify({"error": "剧本文件不存在"}), 404
        with open(file_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        characters = data.get("screenplay", {}).get("characters", [])

    # 简化角色信息
    result = []
    for char in characters:
        result.append({
            "name": char.get("name", ""),
            "role": char.get("role", ""),
            "description": char.get("description", "")[:40],
        })
    return jsonify({"characters": result})


@app.route('/api/save/<task_id>', methods=['POST'])
def save_edited(task_id):
    """保存用户编辑后的 YAML 内容"""
    task = tasks.get(task_id)
    if not task:
        return jsonify({"error": "任务不存在"}), 404
    if task.status != "completed" or not task.result_file:
        return jsonify({"error": "任务未完成"}), 400

    request_data = request.get_json()
    if not request_data or "content" not in request_data:
        return jsonify({"error": "缺少内容"}), 400

    content = request_data["content"]

    # 保存到原文件（无论 YAML 是否合法都先保存）
    file_path = OUTPUT_DIR / task.result_file
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"[SAVE] 已保存到: {file_path}")
    except Exception as e:
        return jsonify({"error": f"文件写入失败：{str(e)}"}), 500

    # 确认文件已保存
    if not file_path.exists():
        return jsonify({"error": "文件保存后验证失败"}), 500

    # 验证并重新生成 Word 文档
    yaml_valid = True
    docx_updated = False
    try:
        data = yaml.safe_load(content)
        yaml_valid = True
        screenplay = data.get("screenplay", data)
        docx_filename = f"{task_id}_screenplay.docx"
        docx_path = OUTPUT_DIR / docx_filename
        create_screenplay_docx(screenplay, str(docx_path))
        docx_updated = True
    except yaml.YAMLError as e:
        yaml_valid = False
        print(f"[WARN] YAML 格式错误: {e}")
    except Exception as e:
        docx_updated = False
        print(f"[WARN] Word 同步失败: {e}")

    return jsonify({
        "message": "保存成功",
        "file_path": str(file_path),
        "yaml_valid": yaml_valid,
        "docx_updated": docx_updated,
    })


@app.route('/api/export_lines/<task_id>/<path:character_name>')
def export_character_lines(task_id, character_name):
    """导出指定角色的台词"""
    task = tasks.get(task_id)
    if not task:
        return jsonify({"error": "任务不存在"}), 404
    if task.status != "completed":
        return jsonify({"error": "任务未完成"}), 400

    # 从 YAML 文件读取剧本数据
    file_path = OUTPUT_DIR / task.result_file
    if not file_path.exists():
        return jsonify({"error": "剧本文件不存在"}), 404

    with open(file_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    screenplay = data.get("screenplay", {})
    lines = extract_character_lines(screenplay, character_name)

    # 生成导出文件
    safe_name = character_name.replace(" ", "_")
    export_filename = f"{task_id}_{safe_name}_lines.txt"
    export_path = str(OUTPUT_DIR / export_filename)

    metadata = screenplay.get("metadata", {})
    title = metadata.get("title", "未命名剧本")

    # 写入 TXT 文件
    with open(export_path, 'w', encoding='utf-8') as f:
        f.write(f"{title} — {character_name} 台词集\n")
        f.write("=" * 50 + "\n\n")

        if not lines:
            f.write("（该角色在剧本中没有台词）\n")
        else:
            current_act = 0
            for line_data in lines:
                if line_data["act_number"] != current_act:
                    current_act = line_data["act_number"]
                    f.write(f"\n{'─' * 40}\n")
                    f.write(f"第{current_act}幕 {line_data['act_title']}\n")
                    f.write(f"{'─' * 40}\n\n")

                f.write(f"【场景 {line_data['scene_number']} — {line_data['location']} / {line_data['time']}】\n")
                if line_data["direction"]:
                    f.write(f"（{line_data['direction']}）\n")
                f.write(f"{line_data['content']}\n\n")

    return send_file(
        export_path,
        as_attachment=True,
        download_name=f"{character_name}_台词.txt",
    )


# ====== 测试样例 API ======

SAMPLE_DIR = Path('examples').resolve()
SAMPLE_FILES = [
    Path('变形记.docx'),
    Path('变色龙.docx'),
    Path('祝福.docx'),
]

@app.route('/api/samples')
def list_samples():
    """返回可用的测试样例列表"""
    samples = []
    # 扫描 examples 目录
    for f in SAMPLE_DIR.iterdir():
        if f.suffix.lower() in ('.txt', '.docx', '.doc', '.pdf'):
            samples.append({
                "name": f.name,
                "size": f.stat().st_size,
                "ext": f.suffix.lower(),
            })
    # 扫描根目录下的样例文件
    for f in SAMPLE_FILES:
        if f.exists():
            samples.append({
                "name": f.name,
                "size": f.stat().st_size,
                "ext": f.suffix.lower(),
            })
    return jsonify({"samples": samples})


@app.route('/api/samples/<path:filename>')
def get_sample(filename):
    """获取测试样例文件"""
    # 先检查 examples 目录
    file_path = SAMPLE_DIR / filename
    if not file_path.exists():
        # 再检查根目录
        file_path = Path(filename).resolve()
        if not file_path.exists() or file_path.parent != Path.cwd():
            return jsonify({"error": "样例文件不存在"}), 404
    return send_file(str(file_path))


if __name__ == '__main__':
    print("\n  AI 小说转剧本工具 - Web 版")
    print("  访问 http://localhost:5000 开始使用\n")
    app.run(debug=True, port=5000)
