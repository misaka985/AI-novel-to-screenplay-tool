"""
提示词模板：用于指导 AI 进行小说到剧本的转换
"""

# 系统提示词：设定 AI 角色
SYSTEM_PROMPT = """你是一位专业的剧本改编师，擅长将小说文本转化为结构化的剧本格式。
你需要：
1. 从小说文本中提取场景、角色、对白和动作描写
2. 将叙事转化为可视化的场景描述
3. 将心理描写转化为角色的动作或对白暗示
4. 保持原作的情感基调和故事节奏
5. 输出严格的 JSON 格式（后续会转为 YAML）

注意事项：
- 内心独白转化为旁白（voiceover）或通过动作/表情表现
- 环境描写转化为场景描述（scene description）
- 保留关键对白，可适当精简或改写以适应剧本节奏
- 每个场景需要明确的时间和地点"""

# 角色提取提示词
CHARACTER_EXTRACTION_PROMPT = """请从以下小说文本中提取所有出场角色的信息。

小说文本：
{text}

请以 JSON 格式输出，格式如下：
{{
  "characters": [
    {{
      "name": "角色姓名",
      "description": "外貌和性格简述（一句话）",
      "role": "主角/配角/龙套",
      "relationships": ["与其他角色的关系描述"]
    }}
  ]
}}

只输出 JSON，不要其他内容。"""

# 单章节转换提示词
CHAPTER_CONVERSION_PROMPT = """请将以下小说章节转换为剧本格式。

章节标题：{chapter_title}
章节内容：
{chapter_content}

已知角色列表：
{characters_json}

请以 JSON 格式输出，格式如下：
{{
  "scenes": [
    {{
      "scene_number": 1,
      "location": "场景地点",
      "time": "时间（如：日/夜/黄昏）",
      "description": "场景环境描述",
      "events": [
        {{
          "type": "action/dialogue/voiceover/transition",
          "character": "角色名（action/dialogue/voiceover时必填）",
          "content": "具体内容",
          "direction": "舞台指示/表演指导（可选）"
        }}
      ]
    }}
  ]
}}

转换要求：
1. 将叙事分解为具体的场景（场景变换时需新开 scene）
2. 对白保持原文风格，可适当精简
3. 心理活动转为 voiceover 或动作表现
4. 每个场景必须有明确的地点和时间
5. action 描述角色的动作和表情
6. transition 用于场景过渡（如：切到、淡入、淡出）

只输出 JSON，不要其他内容。"""

# 整体结构整合提示词
METADATA_PROMPT = """根据以下小说信息，生成剧本的元数据。

小说标题（如果能识别）：从文本推断
总章节数：{chapter_count}
主要角色：{main_characters}
故事梗概（根据前几章推断）：请用2-3句话概括

请以 JSON 格式输出：
{{
  "title": "剧本标题",
  "genre": "类型（如：剧情/悬疑/爱情/奇幻）",
  "synopsis": "故事梗概（2-3句）",
  "total_acts": 幕数（建议值）,
  "tone": "基调（如：沉重/轻快/悬疑/温馨）"
}}

小说前三章内容摘要：
{summary}

只输出 JSON，不要其他内容。"""
