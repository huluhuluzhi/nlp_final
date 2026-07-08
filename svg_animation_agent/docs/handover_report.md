# SVG 教学信息图生成系统 — 大作业实现报告

> 本文档为课程大作业的详细实现说明，供 GPT 生成正式大作业报告时参考使用。
> 读者可将此文档作为原始素材，按照课程要求重组为正式论文格式。

---

## 1. 项目概述

**项目名称**：基于结构化动画规划与自反馈修复的多智能体 SVG 动画教学信息图生成系统

**核心目标**：将自然语言描述自动转换为可直接打开、可插入报告、可交互且可截图的独立（standalone）SVG 教学信息图。

**技术路线**：
- 使用 DeepSeek V4 Pro 大模型进行结构化内容规划（输出 Pydantic 校验的 DiagramSpec）
- 使用 Python 确定性组件进行 SVG 精确排版与动效合成
- 使用多维度 Validator 进行质量自检，RepairAgent 进行规则驱动的自动修复
- 所有内容最终渲染为 standalone SVG，不依赖外部 CSS/JS/图片

**关键设计决策**：
- **排版优先，动画辅助**：先生成完整可截图的静态 SVG，再叠加低风险路径动画
- **规则修复优先于模型重生成**：常见的结构错误（重复 ID、缺失标题、动画目标漂移）由 RepairAgent 规则驱动修复，不重新调用大模型
- **Diffusion 默认关闭**：纯 SVG 方案截图更稳定、结构更准确
- **editorial_warm_beige 统一视觉风格**：项目中的所有样例统一使用暖米色系

---

## 2. 系统架构

### 2.1 总体流水线

系统由四大模块构成，数据流如下：

```
自然语言 Prompt
    → [IntentAgent] 意图分类
    → [ContentAgent] (调用 DeepSeek 或加载预设) 生成结构化 DiagramSpec
    → [StoryboardAgent] 构建动画阶段 (AnimationStep)
    → [BackgroundGenerator] 生成背景 (Diffusion / Pillow / 纯 SVG)
    → [InfographicComposer] 根据 scene_key 选择渲染器
    → [SVG Validators 多维校验]
    → [RepairAgent] 自动修复结构错误
    → [InfographicComposer 重新渲染]
    → [Screenshot Module] 截图 (Playwright / CairoSVG / 系统浏览器)
    → [ReportValidator] 输出完整 evaluation JSON
```

### 2.2 模块划分

| 层级 | 模块 | 职责 |
|------|------|------|
| Agent 层 | IntentAgent | 基于关键词规则识别 diagram_type |
|  | ContentAgent | 调用 DeepSeek 生成 DiagramSpec 或从预设加载 |
|  | StoryboardAgent | 为每个内容节点分配动画阶段 |
|  | AnimationAgent | 序列化动画配置供前端 JS 使用 |
|  | RepairAgent | 基于规则的自动修复（重复 ID、缺失标题等） |
| Renderer 层 | SceneComposer | 根据 scene_key 分派到特定或通用渲染器 |
|  | InfographicComposer | 高层合成器，调用 Component Library |
|  | Component Library | Panel、Card、Arrow、Badge、Token Blocks 等纯 SVG 组件 |
|  | Layout Engine | 布局规划（固定场景 1500×950，通用场景自动计算） |
|  | 5 个固定渲染器 | LLM 原理、词向量、中山大学历史、咖啡链、视频比例 |
| Validator 层 | SVGValidator | XML 结构、viewBox、title、重复 ID |
|  | StandaloneSVGValidator | 独立 SVG 完整性、调色板合规、禁止动画 |
|  | AnimationValidator | 动画 target DOM 存在性 |
|  | LayoutValidator | Panel/Card/Text/Icon 重叠与越界检测 |
|  | ScreenshotValidator | 截图文件校验 |
|  | VisualRichnessValidator | 视觉丰富度规则化评分 |
|  | ReportValidator | 汇总所有指标 |
| 前端层 | Streamlit Frontend | 交互界面、预设检测、生成与修改 |
|  | GenerationService | 调度 preset/generated/revised 三种流程 |
|  | DirectSVGClient | DeepSeek 直出 SVG |
|  | PresetRouter | 三级预设匹配（精确/归一化/关键词） |
|  | PromptBuilder | 前端 prompt 工程（严格约束） |

---

## 3. 数据模型: DiagramSpec

### 3.1 核心 Pydantic 模型

`schemas/diagram_schema.py` 定义了项目的统一中间表示（Unified Intermediate Representation），使用 Pydantic v2 进行严格的类型校验。

```python
class DiagramSpec(BaseModel):
    diagram_type: Literal["flowchart", "timeline", "concept", "ratio_chart"]
    title: str                        # 主标题（不能为空）
    subtitle: str                     # 副标题
    language: Literal["zh", "en"]     # 语言
    theme: Theme                      # 颜色主题（editorial_warm_beige）
    nodes: list[Node]                 # 流程图节点
    edges: list[Edge]                 # 边关系
    timeline_events: list[TimelineEvent]  # 时间线事件
    ratio_items: list[RatioItem]      # 比例项
    concept_blocks: list[ConceptBlock]    # 概念块
    animation_plan: list[AnimationStep]   # 动画计划
    interaction: Interaction          # 交互配置
    layout: LayoutSpec                # 布局规格
    visual: VisualSpec                # 视觉规格
    infographic_plan: InfographicPlan # 高层信息图计划
    summary: str                      # 摘要
```

### 3.2 关键子模型

- **Node**：`id`, `label`, `short_label`, `description`, `icon_prompt`, `icon_path`
- **Edge**：`source`, `target`, `label`
- **TimelineEvent**：`id`, `year`, `label`, `short_label`, `description`
- **RatioItem**：`id`, `label`, `short_label`, `value` (float, ≥0), `description`
- **ConceptBlock**：`id`, `label`, `short_label`, `description`, `icon_prompt`, `icon_path`
- **AnimationStep**：`stage` (≥1), `target_id`, `effect` (fade_in/draw_line/grow_bar/pop_in/slide_in/path_draw/focus_highlight/ratio_grow), `duration` (0.6s default), `explanation`
- **LayoutSpec**：`strategy`, `density` (compact/normal/spacious), `canvas_width`, `canvas_height`
- **VisualSpec**：`template_style`, `shape_style`, `connector_style`, `background_mode`, `decoration_level`
- **InfographicPlan**：`composition_type`, `main_story`, `panels`, `visual_metaphors`, `key_relations`, `scene_key`

### 3.3 模型验证特性

- HEX 颜色格式自动校验（`#[0-9a-fA-F]{6}`）
- `title` 不可为空白字符串
- `AnimationStep.stage` ≥ 1
- `AnimationStep.duration` ∈ (0, 10]
- `RatioItem.value` ≥ 0
- 兼容旧版 prompt 的扁平字段自动迁移到 `infographic_plan` 嵌套结构
- `content_ids()` 方法返回所有可能被动画定位的 ID，包括 `edge_{source}_{target}` 格式

---

## 4. Agent 层实现细节

### 4.1 IntentAgent (agents/intent_agent.py)

**设计**：纯规则驱动的意图分类器，完全不依赖模型。基于关键词的子串匹配。

| diagram_type | 关键词 |
|---|---|
| `ratio_chart` | 比例, 倍, times more, ratio, 数量关系 |
| `timeline` | 发展历程, 历史, 时间线, timeline, history |
| `flowchart` | 流程, 生产链, 步骤, from, to, pipeline |
| `concept` (默认) | 解释, 原理, 概念, what is, how does |

未匹配时默认返回 `"concept"`。

### 4.2 ContentAgent (agents/content_agent.py)

**设计**：双模式内容生成器。

**模式一 — 预设加载**：
- 直接从 `examples/*.json` 加载预设的 DiagramSpec
- 用于 5 个课程样例，确保精确可控

**模式二 — DeepSeek 生成**：
- 构建严格的结构化 prompt，要求模型输出合法的 Pydantic 模型 JSON
- `json_utils.extract_json_object()` 处理模型输出的噪音（markdown 围栏、额外文字）
- 使用 Pydantic 的 `model_validate_json()` 验证并解析
- 通过 `model_dump(mode="json")` 序列化为规范的 JSON

**归一化处理**：
- `last_normalizations` 记录所有字段清理操作
- `last_error` 捕获处理过程中的异常但不中断流程
- `last_mode` 记录内容来源模式（"preset" / "generated"）

### 4.3 StoryboardAgent (agents/storyboard_agent.py)

**设计**：为每个内容节点自动生成动画阶段。

**动画阶段生成逻辑**：

- **flowchart**：为每个 node 生成 `focus_highlight` 效果，节点间插入 `path_draw` 边动画
- **timeline**：为每个 event 生成 `pop_in` 效果
- **ratio_chart**：为每个 ratio_item 生成 `ratio_grow` 效果
- **concept**：为每个 concept_block 生成 `focus_highlight` 效果

**关键特性**：
- 如果已有合法 animation_plan（所有 target_id 均存在），则保留原计划只排序
- `_ensure_content_ids()` 为无 ID 的 timeline_events、ratio_items、concept_blocks 自动生成 ID（event_1, ratio_1, concept_1 等）

### 4.4 AnimationAgent (agents/animation_agent.py)

**设计**：将校验过的 storyboard 阶段序列化为浏览器端 JS 配置。

输出格式：
```json
{
  "stages": [
    {"stage": 1, "target_id": "...", "effect": "...", "duration": 0.6, "explanation": "..."}
  ],
  "interaction": {"mode": "step_click", "enable_hover": true, "enable_autoplay": true}
}
```

这个配置被嵌入 HTML 中的 `animationConfig` 变量，由前端 JS 控制器 (`animation_library.js`) 逐阶段播放。

### 4.5 RepairAgent (agents/repair_agent.py)

**设计**：规则优先的自修复模块，不调用模型。

**修复规则**：

| 问题 | 修复动作 | 示例 |
|---|---|---|
| 空白标题 | 用 prompt 前 60 字符填充 | `prompt[:60]` |
| 重复 ID | `seen[obj.id]` 计数，后缀 `_2` `_3` 等 | `node_1` → `node_1_2` |
| 动画 target 不存在 | 使用 `difflib.get_close_matches()` 模糊匹配最接近的 ID | `target="tokeization"` → `"tokenization"` |
| 无匹配的动画 step | 直接移除 | target 完全无法匹配时删除该 step |

使用 `model_copy(deep=True)` 进行深拷贝，不修改原始 spec。`actions: list[str]` 记录所有修复操作供 evaluation 输出。

---

## 5. Renderer 层实现细节

### 5.1 SceneComposer (renderers/scenes.py)

**设计**：核心调度器，根据 `scene_key` 选择渲染器。

**scene_key 推断**：
1. 优先使用 `spec.infographic_plan.scene_key`
2. 其次按 content_ids 集合匹配：`llm_principle`（包含 text_input, tokenization, transformer_layers, next_token）、`word_embedding`（包含 word_to_vector, semantic_distance, vector_relation）、`sysu_history`（标题含"中山大学"）、`coffee_chain`（包含 planting, picking, roasting, grinding, brewing）、`video_ratio`（包含 kuaishou, tiktok, youtube）
3. 未匹配则返回 "general"，使用通用三分区

**固定场景渲染器**：
| scene_key | Renderer | 布局 | 画布 |
|---|---|---|---|
| llm_principle | LLMPrincipleRenderer | 四区域：输入→模型→概率→反馈 | 1500×950 |
| word_embedding | WordEmbeddingRenderer | 三区域：概念+语义空间+应用 | 1500×950 |
| sysu_history | SYSUHistoryRenderer | 时间线+校园意象+关键词 | 1500×950 |
| coffee_chain | CoffeeChainRenderer | 故事地图+风味因素 | 1500×950 |
| video_ratio | VideoRatioRenderer | 卡片+公式链+单位块 | 1500×950 |

**通用场景** (`_general` 方法)：
- 三分区布局（核心概念 / 关键过程 / 结果与启示）
- 三个 panel 各 414×650
- 内容项按 3 列均匀分配
- 底部包含反馈弧线和总结 panel

**缺失边处理**：如果 spec 中包含 edges 但固定场景渲染器未显式绘制，SceneComposer 会在底部生成占位的虚线连接器，以确保动画验证能够通过。

### 5.2 Component Library (renderers/components.py)

这是项目的核心 SVG 组件库，所有组件返回纯 SVG 字符串片段，通过 `data-component` 属性标识类型（panel/card/illustration/connector/highlight/annotation/callout），供 Validator 统计。

#### Panel（面板组件）
```python
draw_panel(x, y, w, h, title, theme, subtitle, panel_id)
```
- 圆角矩形（rx=24）+ 左侧装饰条（8px 宽）
- 标题 + 副标题文字
- 可选 theme：blue / green / pink / orange / gray / purple
- 所有 theme 保持 warm beige 底色，通过装饰条颜色区分区域

#### Card（卡片组件）
```python
draw_card(x, y, w, h, title, body, style, *, badge, card_id, role, tooltip, animated, bbox)
```
- 白色圆角卡片 + 顶部装饰条（7px 高）
- 标题 15px + body 12px 文字
- 右上角可选 badge
- 所有内容通过 `data-bbox` 暴露位置给 LayoutValidator

#### Arrow / Curved Arrow（箭头组件）
```python
draw_arrow(x1, y1, x2, y2, style, *, label, connector_id)
draw_curved_arrow(path_d, label, style, *, connector_id)
```
- 支持 straight / curved / thick / dashed / feedback 五种风格
- 使用 SVG `<marker>` 定义箭头末端
- `anim-path-draw` / `anim-dash-flow` CSS class 实现路径动画
- 反馈箭头使用 `#CD6F47` 暖橙色

#### Token Blocks（Token 可视化）
```python
draw_token_blocks(x, y, tokens)
```
- 每个 token 一个带颜色的圆角矩形
- 颜色循环：蓝/紫/橙/绿
- `data-illustration="token-blocks"`

#### Transformer Stack（Transformer 层可视化）
```python
draw_transformer_stack(x, y, layers)
```
- 层叠矩形模拟多层 Transformer
- 每层带偏移（6px, -6px）+ 颜色循环
- `.anim-path-draw` + `pathLength="1"`

#### Probability Bars（概率条可视化）
```python
draw_probability_bars(x, y, items, width)
```
- 水平条形图 + 标签 + 数值
- 最高值使用强调色 `#f97316`
- `.anim-bar-grow` 实现增长动画

#### Embedding Space（语义空间可视化）
```python
draw_embedding_space(x, y, w, h, points)
```
- 二维坐标空间 + 散点 + 语义簇虚线椭圆
- 标签自动碰撞检测与位置调整
- 三种颜色编码：royal（紫色）、animal（绿色）、drink（橙色）

#### 场景专用组件
- `draw_coffee_stage_icon(x, y, kind, scale)`：咖啡生产链五阶段图标（plant / cherry / roast / grind / brew）
- `draw_campus_icon(x, y, scale)`：校园建筑轮廓
- `draw_video_platform_card(x, y, label, value, scale, color)`：视频平台比较卡
- `draw_feedback_loop(x, y, w, h, labels)`：自回归反馈循环

#### Box-aware 组件 API
新版的 `draw_panel_box()`、`draw_card_box()`、`draw_arrow_between()` 等函数：
- 显式接收并返回 `Box` 对象
- 所有子元素（title、label、description、icon）都有自己的 `data-bbox`
- 使用 `place_icon_and_text()` 统一划分三区（icon / label / description）
- 通过 `route_arrow()` 从边缘中心连接节点，避免箭头穿过文字

### 5.3 Layout Engine (renderers/layout_engine.py)

**InfographicLayoutEngine** 的职责：
- **`fixed_boxes(scene_key)`**：返回 5 个固定场景的精确 Box 坐标（1500×950）
- **`plan(spec, scene_key)`**：通用场景的 Region 规划

**Composition 类型**：
| 类型 | 适用场景 | Region 数量 |
|---|---|---|
| `multi_panel` | LLM 原理等 | 4 个 panel |
| `semantic_space` | 词向量 | 3 个 panel |
| `story_map` | 咖啡链 | 3 个 panel |
| `comparison_infographic` | 视频比例 | 4 个 panel |
| `campus_timeline` | 中山大学 | 3 个 panel |
| `process_with_feedback` | 通用流程 | 4 个 panel |
| `concept_explainer` | 通用概念 | 4 个 panel |

### 5.4 BaseRenderer (renderers/base_renderer.py)

所有渲染器的基类，提供：
- Jinja2 环境初始化（`FileSystemLoader`，模板目录 `templates/`）
- `render()` 方法：组装所有上下文 → 模板渲染 → `apply_editorial_palette()` 强制统一调色板
- `prepare_context()`：子类重写以提供渲染数据

**关键渲染参数**：
- `width` / `height`：canvas 尺寸（覆盖 spec 中的值）
- `animation_config`：从 AnimationAgent.build_config() 获取的 JS 配置
- `background_opacity`：Diffusion 背景 ~0.12，Pillow fallback 提高到 ~0.62-0.88
- `validation_status`：PASS / WARN / pending

**apply_editorial_palette()**：强制替换 SVG 中的颜色值为 warm beige 调色板，防止 DeepSeek 输出蓝绿科技渐变等违和风格。

### 5.5 SVG Animation Styles (renderers/svg_animation_styles.py)

定义所有允许的 SVG 动画 CSS，内联到 SVG 中。

| CSS Class | 动画效果 | 实现方式 | 适用元素 |
|---|---|---|---|
| `anim-path-draw` | 路径绘制 | `stroke-dasharray: 1; stroke-dashoffset: 1` → 0 | 连接线 |
| `anim-dash-flow` | 虚线流动 | `stroke-dashoffset` 从 0 → -36 | 反馈弧线 |
| `anim-line-grow` | 线条生长 | `scaleX(0)` → `scaleX(1)` | 坐标轴 |
| `anim-bar-grow` | 条形图增长 | `scaleX(0)` → `scaleX(1)` | 概率条、比例条 |
| `anim-steam-rise` | 蒸汽上升 | `translateY` 0 → -18px | 咖啡杯 |
| `anim-fade-soft` | 淡入 | `opacity: 0` → 1 | 卡片 |
| `anim-stroke-focus` | 描边高亮 | `stroke-width: 1.2` → 2.1 | 强调 |

**Snapshot 模式**：所有动画可通过 `.snapshot` class 或 `data-state="snapshot"` 快速切换至完成态，确保截图不受动画初始状态影响。

**无障碍**：`@media (prefers-reduced-motion)` 支持，将所有动画时长压缩至 0.01ms。

---

## 6. Validator 层实现细节

### 6.1 SVGValidator (validators/svg_validator.py)

**校验步骤**：
1. 正则提取 HTML 中的 `<svg>...</svg>`
2. `xml.etree.ElementTree.fromstring()` 解析 XML
3. 检查 `viewBox` 是否为 4 个数值
4. 检查是否有重复的 SVG ID
5. 检查是否有非空的 `<title>` 元素
6. 根据 `data-role` 属性统计内容节点数，与 spec 对比
7. 检查 `#diagram-background` 层是否存在

**返回值**：`{"valid": bool, "errors": list[str], "warnings": list[str], ...}`

### 6.2 StandaloneSVGValidator (validators/standalone_svg_validator.py)

**校验维度**：
1. SVG 文件是否存在
2. XML 是否是合法的 SVG 元素
3. 是否包含内联 `<style>`（不依赖外部 CSS）
4. 是否有外部资源引用（`href` / `xlink:href` 非 `#` 开头 / 非 `data:`）
5. 禁止 emoji 检测：🚀 ✨ 🔥 💡 ❤️ 👀 ⚡ 🎯 🧠 🤖
6. 禁止颜色检测：`#2563eb` 等科技蓝
7. 禁止动画检测：`anim-pop` / `anim-bounce` / `anim-jump` / `anim-float-large` / `anim-rotate` / `anim-scale-big` / `rotate-slow`
8. 动画路径是否缺失 `pathLength="1"`
9. Warm beige palette 完整性：`#EFEAE0` / `#1A1A1A` / `#CD6F47` 全部出现
10. @keyframes 完整性：`drawPath` / `dashFlow` 等关键帧

**特殊校验**：当文件名为 `coffee_chain` 时，要求至少有一个蒸汽动画 (`anim-steam-rise`)

### 6.3 AnimationValidator (validators/animation_validator.py)

**校验步骤**：
1. 提取 HTML 中所有 `id="..."` 属性
2. 比对 spec.animation_plan 中所有 target_id 是否存在于 HTML DOM
3. 正则提取 `const animationConfig = {...}` JSON
4. 校验 JSON 中 stages 数组非空
5. 校验每个 stage 都有非空的 explanation

**评价指标**：
- `targets_valid`：是否所有 target 都存在
- `stage_completion_rate`：有效 target 数 / 总 target 数
- `stage_count`：实际 stages 数量

### 6.4 LayoutValidator (validators/layout_validator.py)

**设计**：从 HTML 中收集所有带 `data-bbox` 属性的元素，构建 `Box` 对象列表，然后进行多维碰撞检测。

**检测类型**：
1. **Panel 重叠**：同层 panel 之间的重叠（padding=2）
2. **Card 重叠**：同一 panel 内 card 之间的重叠（padding=4）
3. **Text/Icon 重叠**：同一 parent 下 text 与 icon 之间的重叠（padding=4）
4. **Text→Card 溢出**：text box 超出其父 card 边界
5. **Card→Panel 溢出**：card box 超出其父 panel 边界
6. **画布越界**：任何 box 超出 canvas boundary
7. **文本截断**：检测 `data-text-overflow="true"`
8. **过长文字节点**：`<text>` 内容超过 45 字符
9. **箭头不可审计**：connector 缺少 `data-arrow-source` / `data-arrow-target`
10. **对齐警告**：同行 panel 高度不一致、同列 panel 宽度不一致等

**碰撞检测算法**（`utils/geometry.py`）：
```python
def boxes_overlap(a: Box, b: Box, padding: float = 0) -> bool:
    return not (a.right + padding <= b.x or b.right + padding <= a.x
                or a.bottom + padding <= b.y or b.bottom + padding <= a.y)
```

**评价输出**：`overlap_count`, `out_of_bounds_count`, `text_icon_overlap_count`, `text_card_overflow_count`, `card_panel_overflow_count`, `layout_quality_pass`（综合布尔值）

### 6.5 ScreenshotValidator (validators/screenshot_validator.py)

**校验**：
1. 截图文件是否存在
2. 文件大小是否 ≥ 1500 bytes
3. Pillow `Image.open()` + `verify()` 是否通过

### 6.6 VisualRichnessValidator (validators/richness_validator.py)

**评分公式**（满分 1.0）：

| 指标 | 权重 | 计算方式 |
|---|---|---|
| Panel 数量 | 0.18 | min(1.0, panels / 3) |
| 纯 SVG 插图 | 0.14 | min(1.0, illustrations) |
| Connector 数量 | 0.12 | min(1.0, connectors) |
| 曲线路径 | 0.10 | 有/无 |
| 反馈循环 | 0.05 | 有/无 |
| 强调元素 | 0.08 | 有/无 |
| 语义注释 | 0.08 | 有/无 |
| Card 数量 | 0.12 | min(1.0, cards / 4) |
| Annotation | 0.08 | 有/无 |
| Callout | 0.05 | 有/无 |
| 布局警告 | -0.04/个 | 最多扣 0.25 |

### 6.7 ReportValidator (validators/report_validator.py)

**build()**：汇总所有 validator 输出为单一 evaluation JSON，包含：
- 基本信息：sample_name, diagram_type
- SVG 指标：svg_valid, svg_standalone_valid, uses_warm_beige_palette
- 动画指标：animation_targets_valid, stage_completion_rate, animation_stages
- 布局指标：overlap_count, out_of_bounds_count, layout_quality_pass
- 截图指标：screenshot_success, screenshot_size_bytes
- 视觉丰富度：visual_richness_score, num_panels, num_illustrations, num_connectors
- 修复记录：repair_count, repair_actions
- 背景信息：background_mode
- 警告与错误汇总

**summarize()**：汇总多个 evaluation 为批量报告，包含：
- svg_valid_rate, render_success_rate, screenshot_success_rate
- average_stage_completion_rate, average_repair_count
- total_overlap_count, total_out_of_bounds_count
- layout_pass_rate, layout_quality_pass_rate
- standalone_svg_valid_rate, warm_beige_palette_rate
- average_path_animation_count, standalone_animation_pass_rate
- average_visual_richness_score

---

## 7. Schema 模型定义

`schemas/diagram_schema.py` 中定义了完整的 Pydantic v2 模型体系。

**模型层次**：
```
DiagramSpec
├── Theme (style, primary_color, accent_color, background)
├── Node (nodes[])
├── Edge (edges[])
├── TimelineEvent (timeline_events[])
├── RatioItem (ratio_items[])
├── ConceptBlock (concept_blocks[])
├── AnimationStep (animation_plan[])
├── Interaction (mode, enable_hover, enable_autoplay)
├── LayoutSpec (strategy, density, canvas_width, canvas_height)
├── VisualSpec (template_style, shape_style, connector_style, ...)
└── InfographicPlan (composition_type, main_story, panels[], ...)
```

**合规性**：TypeError / ValueError → PydanticValidationError → 封装为字符串错误，不阻塞主流程。

---

## 8. Diffusion 模块

**位置**：`diffusion/` 目录

**设计决策**：此模块虽然被包含在项目中，但课程大作业最终使用的方案是纯 SVG 路径。Diffusion 接口保留是为了在论文中提到"我们尝试调用 Diffusion 模型但是效果非常不好，因此最后放弃"。

### 8.1 BackgroundGenerator

- 调用 StableDiffusionPipeline（Stable Diffusion v1.5）
- 生成 768×448 后缩放到 1200×700
- 对比度降低到 0.72，与白色以 0.42:0.58 比例混合
- 失败时降级到 `FallbackBackground`（Pillow 梯度渐变 + 装饰点/线）
- `ENABLE_DIFFUSION_BACKGROUND=false` 时不生成任何位图背景

### 8.2 IconGenerator

- 生成 256×256 节点图标
- 默认降级为 emoji 回退（`get_fallback_icon()`）
- `CUDA unavailable` 时抛出异常降级

### 8.3 FallbackBackground

基于 Pillow 的学术风格背景：
- 软渐变（根据不同 diagram_type 选择调色板）
- 抽象装饰点（random 种子保证可复现）
- 网格（timeline）/ 波纹（concept）/ 通用装饰

---

## 9. 截图模块

**位置**：`utils/screenshot_utils.py`

**三级降级策略**：
1. **Playwright**（主策略）：打开 HTML/SVG，切换到 `static-full` / `snapshot` 状态，等待 500ms 后截图
2. **CairoSVG**（备选）：解析 HTML 提取内联 SVG，转换为 PNG，输出宽度 1200px
3. **系统浏览器**（最后）：尝试已安装的 Edge / Chrome headless 模式

所有截图失败仅记入 evaluation 日志，不会使 SVG 生成流程崩溃。截图前删除同名旧 PNG，防止失败时误用历史文件。

**截图状态控制**：
- `full`：完整静态图，所有内容可见
- `initial`：动画初始状态（部分内容隐藏）

---

## 10. Streamlit 前端 (app.py)

**运行方式**：`streamlit run app.py`

**架构**：
```
app.py (UI 层)
  → GenerationService (业务逻辑层)
    → PresetRouter (预设检测)
    → PromptBuilder (prompt 组装)
    → DirectSVGClient (DeepSeek API 调用)
  → SessionManager (状态管理)
```

**业务流程**：
1. 用户输入 prompt
2. GenerationService.generate() 被调用
3. PresetRouter.match() 三级匹配（精确 → 归一化 → 关键词）
4. 命中 preset → 直接加载 `outputs/svg/{name}.svg`
5. 未命中 preset → PromptBuilder 组装约束 prompt → DirectSVGClient 调用 DeepSeek
6. DeepSeek 返回 → extract_svg() 提取完整 SVG → 保存到 `outputs/svg/`
7. 结果写入 SessionManager → Streamlit rerun → 显示预览

**继续修改功能**：
- PromptBuilder.build_revision_prompt() 拼接：原始需求 + 当前 SVG 摘录 + 历史修改 + 本次要求
- DeepSeek 根据完整上下文重绘 SVG

**PresetRouter 三级匹配**：
1. 精确匹配：`_normalize()` 去除空格/标点后完全相等
2. 包含匹配：归一化后一方包含另一方
3. 关键词匹配：所有关键词组中的词全部出现

**DirectSVGClient** 特性：
- `temperature=0.18` 保证输出一致性
- 根据系统 prompt 严格约束输出格式
- `extract_svg()` 去除 markdown 围栏，提取 `<svg>...</svg>`
- 首次提取失败时自动重试（`_build_repair_prompt` + `temperature=0.05`）
- 保存原始响应到 `outputs/logs/{name}_raw_response.txt` 便于调试

**前端 prompt 工程亮点**：
- 绝对输出规则：第一行必须是 XML 声明或 `<svg>`，最后一个非空字符必须来自 `</svg>`
- 硬性版式约束：安全区 x=80-1420, y=80-870；只允许横向流程/上下两层/中心辐射三种布局
- 文字约束：主标题 34-44px，卡片标题 22-26px，说明 15-18px，卡片标题中文≤8字
- 动画约束：只允许 opacity/stroke-dashoffset/stroke-width/scaleX/scaleY，禁止弹跳旋转

---

## 11. 排版与文本系统

### 11.1 中英文混排系统 (utils/text_utils.py)

核心函数：
- **`wrap_text(text, max_chars_per_line, max_lines)`**：中文按字符自然分割，英文保持单词完整。使用 `_display_units()` 将英文视为 0.58 个单位宽度，中文字符为 1.0
- **`safe_label(text, max_chars)`**：过长标签自动截断，中文截字符、英文截单词
- **`estimate_text_size(lines, font_size, line_height)`**：估算渲染后的 width/height
- **`auto_node_size(label, description, min_width, max_width)`**：根据内容动态决定卡片尺寸
- **`render_text_block(box, text, ...)`**：在指定 bbox 内渲染文字，输出 `data-text-overflow` 标记

### 11.2 几何引擎 (utils/geometry.py)
- `boxes_overlap()`：AABB 碰撞检测，支持 padding
- `route_arrow()`：从节点边缘中心连接的路径规划
- `place_icon_and_text()`：卡片内三分区划分

---

## 12. 演示说明 — 如何展示大作业

### 运行演示

```powershell
# 1. 生成全部样例（最完整的演示）
python main.py --all

# 2. 流式前端展示
streamlit run app.py

# 3. 单个样例快速展示
python main.py --example llm_principle
python main.py --example coffee_chain
python main.py --example word_embedding
```

### 预设样例展示要点

**llm_principle（LLM 原理）**：
- 四个分区清晰展示：输入→Tokenization→Transformer→概率预测
- 自回归反馈循环可视化是亮点
- 概率条动画展示 token 预测过程

**word_embedding（词向量）**：
- 右侧语义空间展示词向量聚类（royal/animal/drink 三簇）
- `king - man + woman ≈ queen` 类比关系
- 底部四张应用卡覆盖分类/检索/问答/推荐

**sysu_history（中山大学历史）**：
- 交错时间线（奇数事件在上，偶数在下）
- 校园建筑轮廓 SVG 插图
- 发展关键词标签

**coffee_chain（咖啡生产链）**：
- 弯曲故事路径串联五个阶段
- 每个阶段的纯 SVG 小插图（种植/采摘/烘焙/研磨/冲煮）
- 底部五个风味变量卡片

**video_ratio（视频比例）**：
- 20:2:1 极端比例的可视化
- 右侧单位块矩阵（1 / 2 / 4×5 网格）
- 底部公式链（×2 → ×10）

### 评价指标展示

运行 `python main.py --all` 后查看：
- `outputs/logs/evaluation_summary.json`：完整评价指标
- `outputs/logs/{name}_eval.json`：单个样例详细指标
- `outputs/logs/{name}_layout_debug.json`：布局碰撞详细数据

---

## 13. 关键技术决策依据

| 决策 | 选择 | 替代方案 | 原因 |
|---|---|---|---|
| SVG vs HTML Canvas | SVG | Canvas | 矢量图可缩放、可嵌入报告、可被 XML 校验 |
| DeepSeek vs GPT-4o | DeepSeek V4 Pro | GPT-4o | API 成本更低、中文支持好、上下文窗口大 |
| 多 Agent vs 单模型 | 多 Agent 流水线 | 端到端生成 | 结构化中间表示可被 Validator 校验和修复 |
| 规则修复 vs 模型重生成 | RepairAgent 规则修复 | 重新调用大模型 | 确定性、速度快、成本低、可解释 |
| Pydantic vs 无校验 | Pydantic v2 | 纯 dict | 强类型校验、自动 JSON Schema、model_dump |
| Jinja2 vs f-string | Jinja2 模板 | Python f-string | 模板与逻辑分离、更易维护 |
| Standalone SVG vs 依赖外部资源 | 内联所有 CSS/字体 | 外部链接 | 可离线打开、可嵌入报告、截图稳定 |
| 3 级截图策略 | Playwright → CairoSVG → 系统浏览器 | 仅 Playwright | 无环境依赖时仍可截图 |
| Diffusion 默认关闭 | 纯 SVG 暖米色 | Diffusion 背景 | 截图稳定、结构准确、无 GPU 依赖 |
| editorial_warm_beige | 统一暖米色 | 多风格切换 | 课程展示一致性、避免模型风格漂移 |

---

## 14. 已知限制与改进方向

### 当前限制
1. 仅支持中英文，其他语言未经测试
2. 通用场景的排版质量不如五个固定样例
3. DeepSeek 直接生成 SVG（前端模式）的质量不稳定，依赖于 prompt 工程约束强度
4. 复杂 prompt（超过 3 个知识点的内容）可能导致 layout 拥挤
5. 没有用户注册/保存系统，所有临时 SVG 存放在本地文件系统

### 改进方向
1. 增加更多固定场景渲染器（覆盖更多课程主题）
2. 引入端到端图像质量评估模型替代规则化的 VisualRichnessValidator
3. 增加 SVG 后处理压缩（减少冗余路径、合并相似颜色）
4. 支持用户自定义品牌调色板
5. 支持导出为 PDF（通过 WeasyPrint 或 Playwright PDF）
6. 增加 WebSocket 实时生成进度推送
