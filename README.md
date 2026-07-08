# 结构化 SVG 教学信息图生成系统

本项目是一个面向自然语言处理课程大作业的 **自然语言到动态 SVG 教学信息图生成系统**。系统可以把用户输入的主题转换为可直接打开、截图和下载的 standalone SVG，并提供命令行批量生成链路与 Streamlit 前端交互链路。

核心思路是把“让大模型直接画图”拆成更稳定的工程流程：对课程指定样例使用结构化 `DiagramSpec`、确定性 renderer、Validator 与 RepairAgent；对前端开放式输入使用严格 prompt 约束 DeepSeek 直接生成 SVG。

![系统总体流程](figures/system_pipeline.png)

## 功能概览

- 支持 5 个课程指定样例：大语言模型原理、词向量、中山大学发展历程、咖啡生产链、视频平台数量比例。
- CLI 支持批量生成 SVG/HTML/PNG 截图、结构化 JSON 和 evaluation 日志。
- Streamlit 前端支持输入 prompt、预览 SVG、下载结果和继续修改。
- 多智能体模块包括 `IntentAgent`、`ContentAgent`、`StoryboardAgent`、`RepairAgent` 和多类 Validator。
- 默认使用暖米色 editorial 风格，强调排版稳定、动画辅助解释。
- Diffusion 背景生成接口保留在 `svg_animation_agent/diffusion/`，但默认关闭；主流程优先使用纯 SVG 几何和确定性布局。

![多智能体分工](figures/agents.png)

## 目录结构

```text
nlp_final/
├── README.md
├── figures/                         # 报告与 README 使用的截图
├── clean_for_github.ps1             # GitHub 上传前清理脚本
└── svg_animation_agent/
    ├── app.py                       # Streamlit 前端入口
    ├── main.py                      # CLI 入口
    ├── config.py                    # 配置与环境变量
    ├── agents/                      # 意图识别、内容规划、动画规划、修复
    ├── diffusion/                   # 可选 Diffusion 背景/图标接口，清理时保留
    ├── examples/                    # 五个课程样例的结构化 JSON
    ├── renderers/                   # SVG/HTML 渲染器与组件
    ├── services/                    # 前端生成、preset 路由、prompt 构造
    ├── validators/                  # SVG、动画、布局、截图与报告校验
    ├── outputs/                     # 运行生成产物，默认不上传 GitHub
    └── requirements.txt
```

## 安装与配置

建议使用 Python 3.10 或以上版本。

```powershell
cd C:\Users\ASUS\Desktop\nlp_final\svg_animation_agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install chromium
```

如果需要调用 DeepSeek，把 `.env.example` 复制为 `.env` 并填入密钥：

```powershell
Copy-Item .env.example .env
```

主要环境变量：

```dotenv
DEEPSEEK_API_KEY=你的 API Key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_TIMEOUT=180
DEEPSEEK_SVG_MAX_TOKENS=12000
ENABLE_DIFFUSION_BACKGROUND=false
```

## 使用方式

生成五个指定样例：

```powershell
cd C:\Users\ASUS\Desktop\nlp_final\svg_animation_agent
python main.py --all
```

生成单个样例：

```powershell
python main.py --example llm_principle
python main.py --example word_embedding
python main.py --example sysu_history
python main.py --example coffee_chain
python main.py --example video_ratio
```

自定义 prompt：

```powershell
python main.py --prompt "解释 Transformer 的注意力机制" --out attention
```

启动前端：

```powershell
streamlit run app.py
```

前端命中五个预设主题时会读取 `outputs/svg/` 中已有 SVG。如果刚清理过输出目录，请先运行：

```powershell
python main.py --all --format svg
```

![前端页面](figures/frontend_app.png)

## 样例效果

| 样例 | 说明 | 截图 |
| --- | --- | --- |
| `llm_principle` | 大语言模型 token、Transformer、概率预测与反馈循环 | ![LLM 原理](figures/llm_principle.png) |
| `word_embedding` | 用二维语义空间解释词向量距离 | ![词向量](figures/word_embedding.png) |
| `sysu_history` | 中山大学发展历程交错时间线 | ![中山大学历史](figures/sysu_history.png) |
| `coffee_chain` | 从咖啡豆到一杯咖啡的生产链 | ![咖啡生产链](figures/coffee_chain.png) |
| `video_ratio` | YouTube、TikTok、Kuaishou 视频数量比例 | ![视频比例](figures/video_ratio.png) |

开放式输入示例：

![RAG 示例](figures/random_rag.png)
![Attention 示例](figures/random_attention.png)
![分类与生成对比](figures/random_classification_generation.png)

## 输出文件

运行后，产物会写入 `svg_animation_agent/outputs/`：

| 目录 | 内容 |
| --- | --- |
| `outputs/svg/` | standalone SVG |
| `outputs/html/` | HTML 预览 |
| `outputs/screenshots/` | PNG 截图 |
| `outputs/json/` | `DiagramSpec` 中间结果 |
| `outputs/logs/` | evaluation、layout debug 和原始响应日志 |
| `outputs/backgrounds/` | 可选背景图 |
| `outputs/icons/` | 可选图标图像 |

这些文件属于生成产物，已在 `.gitignore` 中排除。README 中展示用的图片放在根目录 `figures/`，会保留上传。

## GitHub 上传前清理

根目录提供了清理脚本，默认只预览，不会删除：

```powershell
cd C:\Users\ASUS\Desktop\nlp_final
.\clean_for_github.ps1
```

确认列表无误后再真正清理：

```powershell
.\clean_for_github.ps1 -Apply
```

脚本会清理 Python 缓存、pytest 缓存、`.env`、生成输出、旧 PDF 产物和临时备份文件，并保留：

- `figures/`
- `svg_animation_agent/diffusion/`
- `svg_animation_agent/examples/`
- `svg_animation_agent/requirements.txt`
- `svg_animation_agent/.env.example`

## 测试

```powershell
cd C:\Users\ASUS\Desktop\nlp_final\svg_animation_agent
python -m pytest -q
```

## 说明

本项目为自然语言处理课程期末大作业，仅用于课程展示与学习参考。请不要上传真实 `.env` 或 API Key。
