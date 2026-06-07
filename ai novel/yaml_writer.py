"""
YAML 输出模块：将结构化剧本数据写为符合 Schema 的 YAML 文件
"""
import yaml
from pathlib import Path


class ChineseDumper(yaml.SafeDumper):
    """自定义 Dumper，确保中文正常输出"""
    pass


def str_representer(dumper, data):
    """多行字符串使用 | 块样式"""
    if '\n' in data:
        return dumper.represent_scalar('tag:yaml.org,2002:str', data, style='|')
    return dumper.represent_scalar('tag:yaml.org,2002:str', data)


ChineseDumper.add_representer(str, str_representer)


def format_screenplay_yaml(screenplay: dict) -> dict:
    """
    将 AI 返回的原始数据格式化为符合 schema.yaml 定义的话剧台本结构。
    将 flat scenes 列表按来源章节分组为 acts（幕）。
    """
    # 如果 screenplay 已经包含 acts 结构，直接格式化使用
    if "acts" in screenplay and screenplay["acts"]:
        formatted_acts = []
        for act in screenplay["acts"]:
            formatted_scenes = []
            for scene in act.get("scenes", []):
                formatted_scenes.append({
                    "scene_number": scene.get("scene_number", len(formatted_scenes) + 1),
                    "source_chapter": scene.get("source_chapter", ""),
                    "location": scene.get("location", "未指定"),
                    "interior_exterior": scene.get("interior_exterior", "内景"),
                    "time": scene.get("time", "日"),
                    "time_note": scene.get("time_note", ""),
                    "setting": scene.get("setting", ""),
                    "characters_present": scene.get("characters_present", []),
                    "events": scene.get("events", []),
                    "generation_notes": scene.get("generation_notes", []),
                })
            formatted_acts.append({
                "act_number": act.get("act_number", len(formatted_acts) + 1),
                "title": act.get("title", ""),
                "scenes": formatted_scenes,
            })
        output = {
            "screenplay": {
                "metadata": screenplay.get("metadata", {}),
                "characters": screenplay.get("characters", []),
                "acts": formatted_acts,
            }
        }
        return output

    # 旧格式：从 flat scenes 列表按来源章节分组
    acts = []
    current_chapter = None
    current_scenes = []

    for scene in screenplay.get("scenes", []):
        source = scene.get("source_chapter", "未知")
        if source != current_chapter:
            if current_scenes:
                acts.append({
                    "act_number": len(acts) + 1,
                    "title": current_chapter,
                    "scenes": current_scenes,
                })
            current_chapter = source
            current_scenes = []

        formatted_scene = {
            "scene_number": scene.get("scene_number", len(current_scenes) + 1),
            "source_chapter": scene.get("source_chapter", ""),
            "location": scene.get("location", "未指定"),
            "interior_exterior": scene.get("interior_exterior", "内景"),
            "time": scene.get("time", "日"),
            "time_note": scene.get("time_note", ""),
            "setting": scene.get("setting", ""),
            "characters_present": scene.get("characters_present", []),
            "events": scene.get("events", []),
            "generation_notes": scene.get("generation_notes", []),
        }
        current_scenes.append(formatted_scene)

    if current_scenes:
        acts.append({
            "act_number": len(acts) + 1,
            "title": current_chapter,
            "scenes": current_scenes,
        })

    output = {
        "screenplay": {
            "metadata": screenplay.get("metadata", {}),
            "characters": screenplay.get("characters", []),
            "acts": acts,
        }
    }

    return output


def write_yaml(screenplay: dict, output_path: str) -> str:
    """
    将剧本数据写入 YAML 文件。
    返回输出文件路径。
    """
    # 确保输出目录存在
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    # 格式化数据
    formatted = format_screenplay_yaml(screenplay)

    # 写入 YAML
    with open(path, 'w', encoding='utf-8') as f:
        # 写入文件头注释
        f.write("# ===========================================\n")
        f.write("# AI 生成话剧台本 - 由小说自动转换\n")
        f.write("# 本文件符合 schema.yaml 定义的话剧台本格式\n")
        f.write("# 可自由编辑修改以打磨最终剧本\n")
        f.write("# ===========================================\n\n")

        yaml.dump(
            formatted,
            f,
            Dumper=ChineseDumper,
            allow_unicode=True,
            default_flow_style=False,
            sort_keys=False,
            width=120,
        )

    return str(path)
