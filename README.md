# AI 小说转剧本工具

将小说文本自动转换为结构化 YAML 格式剧本，帮助作者快速获得可编辑的剧本初稿。

## 功能特点

- 自动识别章节结构（支持"第X章"、"Chapter X"等多种格式）
- 智能提取角色信息和关系
- 逐章转换为专业剧本格式（场景、对白、动作、旁白）
- 输出符合自定义 Schema 的 YAML 文件
- 保留原文章节对应关系，方便回溯修改

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

复制环境变量模板并填入你的 DeepSeek API Key：

```bash
cp .env.example .env
```

编辑 `.env` 文件：
```
DEEPSEEK_API_KEY=你的API密钥
```

### 3. 运行

```bash
# 方式一：指定文件路径
python main.py examples/sample_novel.txt

# 方式二：交互式输入
python main.py

# 方式三：网页端交互
python app.py
```

### 4. 查看输出

转换结果保存在 `output/` 目录下，格式为 YAML。

## 项目结构

```
├── main.py                  # 命令行入口
├── config.py                # 配置管理
├── novel_parser.py          # 小说文本解析、章节切分
├── screenplay_converter.py  # 核心 AI 转换逻辑
├── yaml_writer.py           # YAML 输出
├── prompts.py               # AI 提示词模板
├── schema.yaml              # 剧本 YAML Schema 定义
├── SCHEMA_DESIGN.md         # Schema 设计说明文档
├── requirements.txt         # Python 依赖
├── .env.example             # 环境变量模板
└── examples/
    └── sample_novel.txt     # 示例小说（3章悬疑短篇）
```

## 输出示例

```yaml
screenplay:
  metadata:
    title: "暗流"
    genre: "悬疑"
    synopsis: "刑警李明调查一起女作家被杀案，发现死者生前正在撰写揭露商界黑幕的纪实作品..."
  characters:
    - name: "李明"
      role: "主角"
      description: "资深刑警，观察力敏锐"
  acts:
    - act_number: 1
      title: "第一章 暴雨之夜"
      scenes:
        - scene_number: 1
          location: "刑警队办公室/内"
          time: "夜"
          events:
            - type: action
              character: "李明"
              content: "站在窗前抽烟，望着窗外的暴雨"
            - type: dialogue
              character: "王刚"
              content: "老李，现场照片出来了。"
```

## 支持的小说格式

- 文件编码：UTF-8、GBK、GB2312、UTF-16、Big5
- 章节标题格式：
  - `第一章` / `第1章` / `第一回`
  - `Chapter 1` / `CHAPTER 1`
  - `【第一章】`
  - 数字编号 `1.` / `1、`
- 要求：至少包含 3 个可识别章节

## 相关文档

- [schema.yaml](schema.yaml) — 剧本 YAML Schema 定义
- [SCHEMA_DESIGN.md](SCHEMA_DESIGN.md) — Schema 设计原因说明
