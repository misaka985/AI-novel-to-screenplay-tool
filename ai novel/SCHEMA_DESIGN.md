# 剧本 YAML Schema 设计说明

## 概述

本文档说明 `schema.yaml` 中定义的**话剧台本**结构格式，阐述各设计决策的原因。该 Schema 服务于"AI 小说转剧本工具"的输出规范，目标是生成**可编辑、结构清晰、便于后续加工**的话剧台本初稿。

---

## 设计原则

| 原则 | 说明 |
|------|------|
| **可读性优先** | YAML 天然适合人工阅读和编辑，作者无需了解复杂格式即可修改 |
| **层次分明** | 采用 metadata → characters → acts → scenes → events 的清晰层级 |
| **可回溯** | 每个场景标记 `source_chapter`，方便对照原文修改 |
| **可扩展** | 可选字段丰富，适应不同类型作品的需要 |
| **贴近行业** | 事件类型仅保留 `action` 和 `dialogue` 两种，简化话剧台本结构 |

---

## 结构设计详解

### 1. 根节点 `screenplay`

选择单一根节点包裹所有内容，原因：
- 避免 YAML 文件顶层过于扁平
- 方便未来扩展（如添加版本号、工具信息等平级节点）
- 明确文件用途，提高可辨识度

### 2. `metadata` — 元数据

```yaml
metadata:
  title: "剧本标题"
  author: "原作者"
  genre: "类型（正剧/悲剧/喜剧/悲喜剧）"
  logline: "一句话梗概，概括核心冲突"
  theme: "主题思想"
  tone: "整体基调（沉重/轻快/紧张/温情等）"
  time_setting: "时代背景"
  place_setting: "主要地点"
  total_chapters_adapted: 0
```

**设计原因：**
- `author` 记录原作者信息，尊重原作
- `genre` 使用枚举约束，便于后续工具按类型调整转换策略
- `logline` 是好莱坞编剧工具中的核心概念：用一句话概括剧本核心冲突
- `time_setting` 和 `place_setting` 提供全局时空背景
- `total_chapters_adapted` 记录改编覆盖范围

### 3. `characters` — 角色表

```yaml
characters:
  - name: "角色姓名"
    age: "年龄或年龄段"
    gender: "性别"
    occupation: "职业"
    personality: "性格特点"
    description: "完整描述"
    role: "主角/配角/龙套"
    relationships: ["与其他角色的关系列表"]
```

**设计原因：**
- 独立于场景存在，提供全局角色视图
- `role` 三级分类（主角/配角/龙套）辅助作者判断戏份分配
- `relationships` 用数组存储，因为一个角色可能有多重关系
- `personality` 和 `occupation` 是 AI 生成角色时的重要依据
- 所有字段都可在前端角色选择器中展示

### 4. `acts` — 幕结构

```yaml
acts:
  - act_number: 1
    title: "第1幕"
    scenes: [...]
```

**设计原因：**
- 话剧的传统三段式或多段式结构，保持清晰的戏剧节奏
- `title` 幕标题，便于导航
- 幕是组织场景的逻辑容器，允许作者后续重新划分
- AI 自动按章节或场景密度分幕（默认 3 幕）

### 5. `scenes` — 场景

```yaml
scenes:
  - scene_number: 1
    source_chapter: "来源章节名"
    location: "场景地点"
    interior_exterior: "内景/外景"
    time: "时间描述（如：日/夜/夏日午后）"
    time_note: "倒叙/插叙说明（可选，正常时序留空）"
    setting: "布景说明"
    characters_present: ["本场出场角色名列表"]
    events: [...]
    generation_notes: ["AI 修正说明和人工复核建议"]
```

**设计原因：**
- `location` + `interior_exterior` + `time` 是专业剧本场景头（slugline）的核心要素
- `setting` 对应"舞台说明"，是舞美和灯光的参考
- `source_chapter` 实现台本到原文的双向追溯
- `characters_present` 帮助场记快速核对
- `generation_notes` 保留 AI 的创作说明，供人工复核参考
- 场景是剧本的基本单位，时空变化即新场景

### 6. `events` — 事件序列

```yaml
events:
  - type: "action"
    actions:
      - "动作描述 1"
      - "动作描述 2"
  - type: "dialogue"
    character: "说话角色名"
    line: "台词内容"
    parenthetical: "表演提示（可选，如：愤怒地、低声）"
```

**设计原因：**

| 类型 | 用途 | 对应的小说元素 |
|------|------|----------------|
| `action` | 动作/表情描写 | 叙事文字中的动作描写 |
| `dialogue` | 角色对白 | 小说中的对话 |

- 仅保留两种核心事件类型，简化话剧台本结构
- `actions` 使用数组而非字符串，方便后续编排节奏
- `parenthetical` 遵循行业惯例，用于补充对白的说话方式
- 支持向后兼容旧格式（`content` / `direction`）

---

## 为什么选择 YAML 而非 JSON / Fountain / FDX

| 格式 | 优点 | 不适合的原因 |
|------|------|--------------|
| JSON | 机器友好 | 人工编辑困难，大量引号和逗号 |
| Fountain | 行业标准纯文本 | 缺乏结构化，难以程序化处理 |
| FDX (Final Draft) | 专业软件格式 | 私有二进制/XML，门槛高 |
| **YAML** | **人机兼顾** | — |

YAML 的优势：
1. **可读性**：缩进结构直观，接近自然语言
2. **可编辑**：任何文本编辑器即可修改
3. **可解析**：所有主流语言都有 YAML 库
4. **注释支持**：作者可以用 `#` 添加修改备注
5. **多行文本**：`|` 语法天然适合长对白

---

## 项目架构与 Schema 的关系

本项目从输入到输出的完整流程：

```
小说文件 (txt/docx/pdf)
    ↓
[novel_parser.py] 解析章节
    ↓
[screenplay_converter.py] AI 转换 → 生成符合 Schema 的数据结构
    ↓
[yaml_writer.py] 写入 YAML 文件
    ↓
[docx_writer.py] 生成 Word 文档（排版后的话剧台本）
    ↓
[character_lines.py] 导出单角色台词
```

### 关键模块说明

| 模块 | 功能 | 与 Schema 的关系 |
|------|------|------------------|
| `schema.yaml` | 定义数据结构规范 | 是所有模块的参考标准 |
| `yaml_writer.py` | 格式化并写入 YAML | 实现 `format_screenplay_yaml()` 确保输出符合 Schema |
| `docx_writer.py` | Word 文档生成 | 读取符合 Schema 的数据进行排版 |
| `character_lines.py` | 角色台词导出 | 从 Schema 结构中提取 dialogue 事件 |
| `app.py` | 后端 Web API | 存储、修改和传输符合 Schema 的数据 |

---

## 使用建议

1. **初稿生成后**：先浏览 `characters` 确认角色识别是否准确
2. **场景调整**：可自由合并、拆分或重新排序场景
3. **对白打磨**：AI 生成的对白是起点，建议根据角色个性进行个性化修改
4. **删除复核建议**：`generation_notes` 是 AI 留的修正建议，最终版本中可以移除
5. **添加细节**：可以补充 `setting`、`parenthetical` 等可选字段丰富表现力
6. **角色台词导出**：使用前端工具选择角色，快速导出个人台词本

---

## 示例：完整的最小 Schema

```yaml
# ===========================================
# AI 生成话剧台本 - 由小说自动转换
# 本文件符合 schema.yaml 定义的话剧台本格式
# 可自由编辑修改以打磨最终剧本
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

---

## Schema 版本记录

| 版本 | 日期 | 变更 |
|------|------|------|
| 2.0 | 2026-06-07 | 调整为话剧台本专用格式；事件简化为 action/dialogue；新增 generation_notes；完善 metadata 字段 |
| 1.0 | 2026-06-06 | 初始版本 |
