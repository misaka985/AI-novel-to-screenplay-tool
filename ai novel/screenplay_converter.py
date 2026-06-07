"""
核心转换逻辑：调用 DeepSeek API 将小说章节转为剧本结构
"""
import json
from openai import OpenAI
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from config import DEEPSEEK_API_KEY, BASE_URL, MODEL_NAME, MAX_TOKENS, TEMPERATURE
from novel_parser import Chapter
from prompts import (
    SYSTEM_PROMPT,
    CHARACTER_EXTRACTION_PROMPT,
    CHAPTER_CONVERSION_PROMPT,
    METADATA_PROMPT,
)

console = Console()


def create_client() -> OpenAI:
    """创建 DeepSeek API 客户端"""
    if not DEEPSEEK_API_KEY:
        raise ValueError(
            "未设置 DEEPSEEK_API_KEY。\n"
            "请复制 .env.example 为 .env 并填入你的 API Key。"
        )
    return OpenAI(api_key=DEEPSEEK_API_KEY, base_url=BASE_URL)


def call_api(client: OpenAI, prompt: str, system: str = SYSTEM_PROMPT) -> str:
    """调用 DeepSeek API"""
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


def parse_json_response(text: str) -> dict:
    """从 API 响应中解析 JSON，处理可能的 markdown 包裹"""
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
    except json.JSONDecodeError as e:
        console.print(f"[yellow]警告：JSON 解析失败，尝试修复...[/yellow]")
        start = text.find('{')
        end = text.rfind('}')
        if start != -1 and end != -1:
            try:
                return json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                pass
        raise ValueError(f"无法解析 API 返回的 JSON：{e}\n原文：{text[:200]}...")


def extract_characters(client: OpenAI, chapters: list[Chapter]) -> list[dict]:
    """从前几章提取角色信息"""
    combined_text = "\n\n".join(
        f"【{ch.title}】\n{ch.content[:1500]}"
        for ch in chapters[:3]
    )

    prompt = CHARACTER_EXTRACTION_PROMPT.format(text=combined_text)
    response = call_api(client, prompt)
    data = parse_json_response(response)
    return data.get("characters", [])


def convert_chapter(
    client: OpenAI,
    chapter: Chapter,
    characters: list[dict],
) -> list[dict]:
    """将单个章节转换为场景列表"""
    characters_json = json.dumps(characters, ensure_ascii=False, indent=2)

    prompt = CHAPTER_CONVERSION_PROMPT.format(
        chapter_title=chapter.title,
        chapter_content=chapter.content,
        characters_json=characters_json,
    )

    response = call_api(client, prompt)
    data = parse_json_response(response)
    return data.get("scenes", [])


def generate_metadata(
    client: OpenAI,
    chapters: list[Chapter],
    characters: list[dict],
) -> dict:
    """生成剧本元数据"""
    main_chars = ", ".join(c["name"] for c in characters if c.get("role") == "主角")
    if not main_chars:
        main_chars = ", ".join(c["name"] for c in characters[:3])

    summary = "\n".join(
        f"{ch.title}: {ch.content[:200]}..."
        for ch in chapters[:3]
    )

    prompt = METADATA_PROMPT.format(
        chapter_count=len(chapters),
        main_characters=main_chars,
        summary=summary,
    )

    response = call_api(client, prompt)
    return parse_json_response(response)


def group_scenes_into_acts(all_scenes: list[dict], total_acts: int = 3) -> list[dict]:
    """将场景分组到各个幕中"""
    acts = []
    scenes_per_act = len(all_scenes) // total_acts
    remainder = len(all_scenes) % total_acts

    start = 0
    for act_num in range(1, total_acts + 1):
        end = start + scenes_per_act + (1 if act_num <= remainder else 0)
        act_scenes = all_scenes[start:end]

        # 为每场分配幕内场景序号
        for i, scene in enumerate(act_scenes, 1):
            scene["scene_number"] = i

        acts.append({
            "act_number": act_num,
            "title": f"第{act_num}幕",
            "scenes": act_scenes
        })
        start = end

    return acts


def convert_novel(chapters: list[Chapter]) -> dict:
    """
    完整的小说转剧本流程。
    返回结构化的剧本数据字典。
    """
    client = create_client()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("正在分析角色...", total=None)
        characters = extract_characters(client, chapters)
        progress.update(task, description=f"[green]✓ 识别到 {len(characters)} 个角色")
        progress.remove_task(task)

        task = progress.add_task("正在生成剧本元数据...", total=None)
        metadata = generate_metadata(client, chapters, characters)
        progress.update(task, description="[green]✓ 元数据生成完成")
        progress.remove_task(task)

        all_scenes = []
        task = progress.add_task("正在转换章节...", total=len(chapters))

        for i, chapter in enumerate(chapters):
            progress.update(
                task,
                description=f"正在转换：{chapter.title}（{i+1}/{len(chapters)}）"
            )
            scenes = convert_chapter(client, chapter, characters)

            for scene in scenes:
                scene["source_chapter"] = chapter.title

            all_scenes.extend(scenes)
            progress.advance(task)

        progress.update(task, description=f"[green]✓ 全部 {len(chapters)} 章转换完成")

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

    return screenplay