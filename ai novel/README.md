# AI 小说转话剧剧本工具

将小说文本自动转换为规范的话剧剧本格式，帮助作者快速获得可编辑的剧本初稿。

## 功能特点

- **AI 智能转换**：自动识别章节结构，逐章转换为话剧剧本
- **角色提取**：智能提取角色信息和关系（年龄、职业、个性、爱好等）
- **多格式输出**：
  - YAML 结构化剧本文件
  - Word (DOCX) 专业排版剧本（统一宋体）
  - 角色台词导出（TXT 格式）
- **在线编辑**：在浏览器中直接修改 YAML 剧本，保存后自动同步更新 Word 文档
- **角色台词导出**：选择任意角色，导出其全部台词，支持多选批量导出
- **Web 界面**：拖拽上传、实时进度、YAML 预览、在线编辑、一键导出
- **命令行工具**：支持命令行直接调用，适合批量处理
- 遵循话剧剧本创作规范：
  - 空间和时间高度集中
  - 矛盾冲突尖锐突出
  - 语言表现人物个性
  - 通过对白和动作推动情节

## 工作流程

```
上传小说 → 识别章节 → AI 提取角色 → 逐章转换 → 生成 YAML/Word 剧本
                                                      ↓
                                         在线编辑修改 → 保存 → 同步 Word
                                                      ↓
                                         选择角色 → 导出台词 TXT
```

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

#### Web 界面（推荐）

```bash
# 启动 Web 服务
python app.py
```

浏览器访问 `http://localhost:5000`，上传小说文件即可开始转换。

**完整操作流程：**

| 步骤 | 操作 | 说明 |
|------|------|------|
| 1 | 上传文件 | 拖拽或点击上传 TXT/PDF/Word 文件 |
| 2 | 等待转换 | 实时进度条显示解析→提取→转换→生成 |
| 3 | 预览结果 | 查看生成的 YAML 剧本内容 |
| 4 | **在线编辑** | 点击「✏️ 编辑」修改剧本，保存后自动同步 Word |
| 5 | 下载剧本 | 下载 YAML 或 Word 格式的最终剧本 |
| 6 | **导出台词** | 点击「💬 导出台词」，选择角色导出全部台词 |

#### 命令行

```bash
# 方式一：指定文件路径
python main.py examples/sample_novel.txt

# 方式二：交互式输入
python main.py
```

转换完成后，命令行会提示是否导出角色台词。

### 4. 查看输出

转换结果保存在 `output/` 目录下：
- `*_screenplay.yaml` — 结构化剧本文件
- `*_screenplay.docx` — Word 专业排版剧本
- `*_lines.txt` — 角色台词导出文件

## 项目结构

```
├── app.py                    # Flask Web 服务入口
├── main.py                   # 命令行入口
├── config.py                 # 配置管理
├── novel_parser.py           # 小说文本解析、章节切分
├── file_parser.py            # 多格式文件解析（TXT/PDF/DOCX）
├── screenplay_converter.py   # 核心 AI 转换逻辑
├── yaml_writer.py            # YAML 输出
├── docx_writer.py            # Word 文档生成
├── character_lines.py        # 角色台词提取与导出
├── prompts.py                # AI 提示词模板
├── schema.yaml               # 剧本 YAML Schema 定义
├── SCHEMA_DESIGN.md          # Schema 设计说明文档
├── requirements.txt          # Python 依赖
├── .env.example              # 环境变量模板
├── static/                   # Web 前端资源
│   ├── index.html            # 页面结构
│   ├── app.js                # 前端交互逻辑
│   └── style.css             # 样式表
└── examples/
    └── sample_novel.txt      # 示例小说（3章悬疑短篇）
```

## 输出格式

### 标准话剧剧本结构

剧本输出遵循以下标准格式：

```yaml
screenplay:
  metadata:
    title: "话剧名称"
    genre: "正剧/悲剧/喜剧/悲喜剧"
    synopsis: "故事梗概（2-3句话）"
    theme: "主题思想"
    tone: "整体基调"
    time_setting: "时代背景"
    place_setting: "主要地点"
  
  characters:
    - name: "角色姓名"
      age: "年龄或年龄段"
      occupation: "职业"
      personality: "性格特点"
      description: "完整描述"
      role: "主角/配角/龙套"
      relationships: ["与其他角色的关系"]
  
  acts:
    - act_number: 1
      title: "第1幕"
      scenes:
        - scene_number: 1
          location: "场景地点"
          time: "时间描述"
          setting: "布景说明"
          characters_present: ["出场角色"]
          events:
            - type: stage_direction/dialogue/aside/narration
              character: "角色名"
              content: "台词或动作描述"
              direction: "舞台指示（可选）"
```

### 话剧剧本格式说明

根据标准话剧剧本规范：

1. **空间和时间高度集中**：人物、情节、场景高度集中在舞台范围内，篇幅不宜过长，人物不宜过多

2. **矛盾冲突尖锐突出**：抓住核心戏剧冲突，没有矛盾冲突就没有戏剧

3. **语言表现人物性**：每个角色的台词都要体现个性特点，结合服装、形象、动作、表情、语言、道具等

4. **事件类型**：
   - `stage_direction`：舞台指示（布景、上下场、动作等）
   - `dialogue`：角色台词
   - `aside`：旁白或独白（角色面向观众）
   - `narration`：画外旁白（叙述性文字，承上启下）

5. **可使用"旁白"**：用来承上启下或交代时代背景

## 输出示例

```yaml
screenplay:
  metadata:
    title: "暗流"
    genre: "悬疑剧"
    synopsis: "刑警李明调查一起女作家被杀案，发现死者生前正在撰写揭露商界黑幕的纪实作品..."
    theme: "正义与邪恶的较量"
    tone: "沉重紧张"
    time_setting: "当代"
    place_setting: "某城市"
  
  characters:
    - name: "李明"
      age: "三十五岁"
      occupation: "刑警"
      personality: "沉默寡言、观察力敏锐"
      description: "三十五岁，资深刑警，沉默寡言但观察力极强"
      role: "主角"
      relationships: ["王刚的搭档"]
  
  acts:
    - act_number: 1
      title: "第1幕"
      scenes:
        - scene_number: 1
          location: "刑警队办公室/内"
          time: "夜"
          setting: "舞台中央一张办公桌，桌上散落着案件卷宗和照片"
          characters_present: ["李明", "王刚"]
          events:
            - type: stage_direction
              content: "李明站在窗前抽烟，望着窗外的暴雨"
            - type: dialogue
              character: "王刚"
              content: "老李，现场照片出来了。"
              direction: "推门进来，手里拿着一叠照片"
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