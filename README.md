# AI 小说转剧本工具

将小说文本自动转换为结构化 YAML 格式话剧台本，帮助作者快速获得可编辑的剧本初稿。

## 功能特点

- **智能解析**：自动识别章节结构（支持"第X章"、"Chapter X"等多种格式）
- **角色提取**：智能提取角色信息和关系
- **剧本转换**：逐章转换为专业话剧台本格式（场景、对白、动作）
- **Web 界面**：剧院风格 UI，支持拖拽上传、测试样例快速体验
- **在线编辑**：CodeMirror 语法高亮编辑器，实时保存修改
- **Word 导出**：专业排版的话剧台本，包含封面、角色表、分幕分场
- **角色台词导出**：按角色提取台词，生成演员专用台词本
- **可回溯**：保留原文章节对应关系，方便对照修改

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
# 方式一：命令行指定文件
python main.py examples/sample_novel.txt

# 方式二：命令行交互式输入
python main.py

# 方式三：Web 界面（推荐）
python app.py
# 访问 http://localhost:5000
```

### 4. 查看输出

转换结果保存在 `output/` 目录下：
- `*_screenplay.yaml` — YAML 格式剧本
- `*_screenplay.docx` — Word 格式话剧台本

## 项目结构

```
├── app.py                   # Flask Web 服务入口
├── main.py                  # 命令行入口
├── config.py                # 配置管理
├── novel_parser.py          # 小说文本解析、章节切分
├── screenplay_converter.py  # 核心 AI 转换逻辑
├── yaml_writer.py           # YAML 输出
├── docx_writer.py           # Word 文档生成
├── character_lines.py       # 角色台词导出
├── prompts.py               # AI 提示词模板
├── schema.yaml              # 剧本 YAML Schema 定义
├── SCHEMA_DESIGN.md         # Schema 设计说明文档
├── requirements.txt         # Python 依赖
├── .env.example             # 环境变量模板
├── static/
│   ├── index.html           # Web 界面
│   ├── app.js               # 前端交互逻辑
│   ├── style.css            # 剧院风格样式
│   └── bg.jpg               # 背景图
├── examples/
│   └── sample_novel.txt     # 示例小说
├── 变形记.docx              # 测试样例
├── 变色龙.docx              # 测试样例
├── 祝福.docx                # 测试样例
└── output/                  # 输出目录
```

## 输出示例

```yaml
# ===========================================
# AI 生成话剧台本 - 由小说自动转换
# ===========================================

screenplay:
  metadata:
    title: "变色龙"
    author: "契诃夫"
    genre: "喜剧"
    logline: "警官奥楚蔑洛夫在处理狗咬人事件中反复无常，暴露其见风使舵的本性。"
    theme: "批判沙皇专制制度下小官僚的奴性与虚伪"
    tone: "讽刺"
    time_setting: "19世纪末"
    place_setting: "俄国某小镇广场"
    total_chapters_adapted: 1

  characters:
    - name: "奥楚蔑洛夫"
      age: "中年"
      gender: "男"
      occupation: "警官"
      personality: "见风使舵、虚伪、欺软怕硬"
      description: "穿着新军大衣的警官，在广场上巡行"
      role: "主角"
      relationships: ["叶尔德林的上司"]

  acts:
    - act_number: 1
      title: "第1幕"
      scenes:
        - scene_number: 1
          source_chapter: "第一章"
          location: "市集广场"
          interior_exterior: "外景"
          time: "日"
          setting: "木柴厂大门口，周围聚着一群人"
          characters_present: ["奥楚蔑洛夫", "叶尔德林", "赫留金"]
          events:
            - type: "action"
              actions:
                - "奥楚蔑洛夫穿着新军大衣，提着小包，穿过市集广场"
                - "他身后跟着叶尔德林，端着一篮没收来的醋栗"
            - type: "dialogue"
              character: "赫留金"
              line: "长官，您行行好！这狗咬了我的手指头！"
              parenthetical: "举着血淋淋的手指头"
          generation_notes:
            - "建议在开场添加更多环境描写，营造市集的热闹氛围"
```

## 支持的小说格式

- **文件格式**：TXT、PDF、Word (.docx)
- **文件编码**：UTF-8、GBK、GB2312、UTF-16、Big5
- **章节标题格式**：
  - `第一章` / `第1章` / `第一回`
  - `Chapter 1` / `CHAPTER 1`
  - `【第一章】`
  - 数字编号 `1.` / `1、`
- **要求**：至少包含 3 个可识别章节

## Web 界面功能

| 功能 | 说明 |
|------|------|
| **测试样例** | 预置经典小说，一键加载快速体验 |
| **拖拽上传** | 支持拖拽文件到上传区域 |
| **进度显示** | 实时显示转换进度和当前步骤 |
| **YAML 预览** | 语法高亮显示生成的剧本 |
| **在线编辑** | CodeMirror 编辑器，支持实时保存 |
| **Word 下载** | 一键下载专业排版的 Word 文档 |
| **角色台词** | 选择角色导出个人台词本 |

## 相关文档

- [schema.yaml](schema.yaml) — 剧本 YAML Schema 定义
- [SCHEMA_DESIGN.md](SCHEMA_DESIGN.md) — Schema 设计原因说明

## 许可证

MIT License
