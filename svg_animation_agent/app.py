"""Streamlit frontend for the SVG animation agent.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from services.generation_service import GenerationService
from services.prompt_builder import MODEL_DISPLAY_NAME
from services.session_manager import SessionManager


ROOT = Path(__file__).resolve().parent


def load_css() -> None:
    css_path = ROOT / "frontend" / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def render_header() -> None:
    st.markdown(
        f"""
        <div class="hero">
          <div class="model-badge">当前模型：{MODEL_DISPLAY_NAME}</div>
          <h1>结构化 SVG 教学信息图生成系统</h1>
          <p>用 prompt 工程约束 DeepSeek V4 Pro，生成 Claude / editorial 暖米色风格的 standalone SVG。</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status(session) -> None:
    if not session.svg_content:
        st.info("输入一个主题后点击“生成 SVG”。如果命中 5 个预设题目，会直接加载已优化好的 SVG。")
        return

    if session.mode == "preset":
        message = "当前内容命中预设案例，已直接加载优化好的 SVG。"
    elif session.mode == "revised":
        message = "当前内容基于前一次结果继续修改生成。"
    else:
        message = "当前内容由 DeepSeek V4 Pro 根据严格 prompt 直接生成 standalone 动态 SVG。"

    preset_line = f"｜预设：{session.preset_name}" if session.preset_name else ""
    st.markdown(
        f"""
        <div class="mode-card">
          <strong>当前模式：{session.mode or 'unknown'}</strong>{preset_line}<br/>
          <span class="small-muted">{message}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_svg_result(session) -> None:
    if not session.svg_content:
        return

    st.subheader("SVG 预览")
    svg_base64 = base64.b64encode(session.svg_content.encode("utf-8")).decode("ascii")
    components.html(
        f"""
        <style>
          body {{
            margin: 0;
            background: #EFEAE0;
            font-family: Inter, "Noto Sans SC", "Microsoft YaHei", Arial, sans-serif;
          }}
          .preview-shell {{
            box-sizing: border-box;
            width: 100%;
            min-height: 760px;
            padding: 14px;
            background: #EFEAE0;
            border: 1px solid rgba(26, 26, 26, 0.22);
            overflow: auto;
          }}
          object {{
            display: block;
            width: 100%;
            min-height: 720px;
            border: 0;
            background: #EFEAE0;
          }}
        </style>
        <div class="preview-shell">
          <object
            type="image/svg+xml"
            data="data:image/svg+xml;base64,{svg_base64}"
            aria-label="SVG preview">
          </object>
        </div>
        """,
        height=800,
        scrolling=True,
    )
    st.caption(f"SVG 路径：{session.svg_path}")
    st.download_button(
        "下载当前 SVG",
        data=session.svg_content.encode("utf-8"),
        file_name=Path(session.svg_path).name or "generated.svg",
        mime="image/svg+xml",
        use_container_width=True,
    )


def render_debug_panels(session) -> None:
    if not session.svg_content:
        return

    with st.expander("查看当前最终 prompt"):
        st.code(session.final_prompt or "preset 模式未调用模型", language="markdown")
    with st.expander("查看修改历史"):
        if session.revision_history:
            for index, item in enumerate(session.revision_history, 1):
                st.write(f"{index}. {item}")
        else:
            st.write("暂无修改历史。")
    with st.expander("查看生成日志"):
        if session.logs:
            for item in session.logs[-20:]:
                st.write(item)
        else:
            st.write("暂无日志。")


def main() -> None:
    st.set_page_config(page_title="SVG 动画生成系统", page_icon=None, layout="wide")
    load_css()
    render_header()

    service = GenerationService()
    session = SessionManager.get(st.session_state)

    col_input, col_side = st.columns([2.2, 1])
    with col_input:
        user_prompt = st.text_area(
            "输入需求",
            value=session.original_prompt,
            height=140,
            placeholder="例如：展示训练和推理的区别",
        )
        generate_clicked = st.button("生成 SVG", type="primary", use_container_width=True)

    with col_side:
        st.markdown("#### 使用提示")
        st.write("命中 5 个课程样例时，前端会直接读取 `outputs/svg` 中的现成 SVG。")
        st.write("非预设主题会先拼接严格 prompt，再由 DeepSeek 直接生成最终 standalone 动态 SVG。")
        if st.button("清空当前会话", use_container_width=True):
            SessionManager.clear(st.session_state)
            st.rerun()

    if generate_clicked:
        try:
            with st.spinner("正在生成或加载 SVG..."):
                result = service.generate(user_prompt)
            session = SessionManager.update_from_result(st.session_state, result, original_prompt=user_prompt.strip())
            st.success("SVG 已准备好。")
        except Exception as exc:
            st.error(f"生成失败：{exc}")

    render_status(session)
    render_svg_result(session)

    if session.svg_content:
        st.subheader("继续修改")
        revision_prompt = st.text_area(
            "修改要求",
            height=110,
            placeholder="例如：把结构改成上下两栏，并突出推理阶段的输出。",
        )
        if st.button("继续修改", use_container_width=True):
            try:
                with st.spinner("正在根据修改要求重新生成 SVG..."):
                    result = service.revise(revision_prompt, session)
                SessionManager.append_revision(st.session_state, revision_prompt)
                session = SessionManager.update_from_result(st.session_state, result)
                st.success("已生成修改版 SVG。")
                st.rerun()
            except Exception as exc:
                st.error(f"修改失败：{exc}")

    render_debug_panels(session)


if __name__ == "__main__":
    main()
