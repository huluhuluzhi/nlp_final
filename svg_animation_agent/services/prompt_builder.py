"""Prompt engineering for frontend direct-SVG generation.

The CLI keeps the structured DiagramSpec workflow.  The Streamlit frontend is
different on purpose: non-preset requests ask DeepSeek to directly output the
final standalone animated SVG.
"""

from __future__ import annotations

from dataclasses import dataclass, field


MODEL_DISPLAY_NAME = "deepseek-v4-pro"


DIRECT_SVG_SYSTEM_PROMPT = """你是专业教学信息图 SVG 设计师。你的任务是直接生成最终可运行的 standalone 动态 SVG。

绝对输出规则：
1. 第一行必须是 XML 声明或 <svg ...>；最后一个非空字符必须来自 </svg>。
2. 只输出一个完整 SVG，不要 markdown，不要解释，不要 JSON，不要 HTML。
3. SVG 必须自包含：CSS 写入 <style><![CDATA[...]]></style>，不得依赖外部图片、字体、JS 或网络资源。
4. 根元素必须包含 xmlns、viewBox="0 0 1500 950"、width、height、role="img"；必须包含 <title> 和 <desc>。
5. 不要先分析，不要说“好的”，不要写设计说明；直接输出 SVG。

硬性版式约束：
1. 画布分为安全区：x=80 到 1420，y=80 到 870；所有主要内容必须在安全区内。
2. 必须采用规则网格布局，不允许随意摆放元素。
3. 只允许以下三种布局之一：
   - 横向流程：4 或 5 个等宽卡片，从左到右排列；
   - 上下两层：上层主流程，下层支撑信息；
   - 中心辐射：中心 1 个核心节点，周围最多 4 个节点。
4. 任意两个卡片之间水平或垂直间距必须 ≥ 40。
5. 文字、图形、箭头、图标之间不得重叠。文字距离卡片边缘至少 18。
6. 箭头只能连接卡片边缘中心点，不允许穿过文字或穿过其他卡片。
7. 不要把文字放在线条、箭头、图标、圆点、装饰图形上方。
8. 如果空间不足，优先减少内容数量，而不是缩小字体或强行塞入。

文字约束：
1. 主标题 34-44px，副标题 18-22px，卡片标题 22-26px，说明文字 15-18px。
2. 每个卡片标题中文不超过 8 个字，英文不超过 4 个词。
3. 每个说明最多 2 行，每行中文不超过 14 个字，必须用 <tspan> 手动分行。
4. 不允许出现超出卡片边界的文字。
5. 不允许竖排文字、斜排文字、旋转文字。

图形与图标约束：
1. 图标必须极简，只能使用 circle、rect、line、path 组合。
2. 每个卡片最多 1 个小图标，图标尺寸不超过 34x34。
3. 禁止复杂插画、人物、emoji、大量小圆点、密集节点、随机装饰。
4. 装饰元素只能放在背景边缘，且 opacity ≤ 0.18，不得干扰正文。
5. 图标必须与文字分区摆放：图标在上方或左侧，文字在固定区域内。

视觉风格：
1. Claude / editorial warm beige 风格。
2. 背景 #EFEAE0，辅助底色 #E5DFD2。
3. 主文字 #1A1A1A，次文字 #5C5852，强调色 #CD6F47。
4. serif 大标题 + sans-serif 正文；大量留白，细线框，轻微圆角。
5. 不要科技蓝绿风，不要玻璃拟态，不要强阴影，不要营销 emoji。

动画规则：
1. 动画只服务讲解，不炫技。
2. 只允许 opacity、stroke-dashoffset、stroke-width、scaleX、scaleY。
3. 禁止弹跳、旋转、乱飞、大幅缩放。
4. 动画元素不得改变最终布局位置。
5. 动画总数控制在 8 个以内。

SVG 结构：
1. 使用 <defs> 定义箭头 marker。
2. 使用 <g id="..."> 分组，id 使用英文小写和下划线。
3. 优先使用 rect、circle、path、line、text、tspan。
4. 元素数量控制在 120 到 220 个之间。
5. 文字必须是真实可读内容，不能乱码，不能 lorem ipsum。

输出前自检：
1. 检查所有文字是否在卡片内部。
2. 检查所有箭头是否避开文字和卡片主体。
3. 检查所有卡片是否对齐、等距、留白充足。
4. 如果发现可能重叠，必须简化内容并重新排布。
5. 最终 SVG 保存后应能直接在浏览器打开，适合课程报告截图。"""


@dataclass
class RevisionContext:
    """Context used when the user continues revising a generated SVG."""

    original_prompt: str
    current_svg_path: str = ""
    current_mode: str = ""
    current_svg_content: str = ""
    history: list[str] = field(default_factory=list)


class PromptBuilder:
    """Build final prompts for direct SVG generation."""

    def build_generation_prompt(self, user_prompt: str) -> str:
        return "\n\n".join(
            [
                "用户需求：",
                user_prompt.strip(),
                "请直接输出最终 SVG。不要解释，不要 markdown，不要 JSON。第一行必须是 XML 声明或 <svg>。",
            ]
        )

    def build_revision_prompt(self, revision_prompt: str, context: RevisionContext) -> str:
        history_block = "\n".join(f"{index + 1}. {item}" for index, item in enumerate(context.history)) or "无"
        svg_excerpt = self._clip_svg(context.current_svg_content)
        return "\n\n".join(
            [
                "原始需求：",
                context.original_prompt.strip() or "未记录",
                "当前 SVG 路径：",
                context.current_svg_path or "未记录",
                "当前模式：",
                context.current_mode or "unknown",
                "历史修改：",
                history_block,
                "当前 SVG 摘录：",
                svg_excerpt,
                "本次修改要求：",
                revision_prompt.strip(),
                "请基于当前 SVG 重新输出一个完整 standalone 动态 SVG。不要解释，不要 markdown，不要 JSON。",
            ]
        )

    @staticmethod
    def _clip_svg(svg: str, limit: int = 10000) -> str:
        svg = (svg or "").strip()
        if len(svg) <= limit:
            return svg or "无"
        head = svg[: limit // 2]
        tail = svg[-limit // 2 :]
        return f"{head}\n\n<!-- 中间 SVG 内容因长度省略，请保持整体风格并按修改要求重绘 -->\n\n{tail}"
