#!/usr/bin/env bash
# ============================================================
# GitHub 上传前清理脚本
# 删除编译缓存、自动生成文件、敏感信息等不必要的文件
# ============================================================
# 使用方式（在项目根目录下运行）：
#   bash scripts/clean_for_github.sh
#
# 如果只想预览要删除的文件，先运行：
#   bash scripts/clean_for_github.sh --dry-run
# ============================================================

set -euo pipefail

DRY_RUN="${1:-}"
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

echo "=== 清理项目: $PROJECT_ROOT ==="

if [ "$DRY_RUN" == "--dry-run" ]; then
    echo "[DRY-RUN] 以下文件将被删除（预览模式）："
    echo ""
fi

# ---------- 1. Python 编译缓存 ----------
echo "[1/7] Python __pycache__ / .pyc 文件..."
if [ "$DRY_RUN" == "--dry-run" ]; then
    find . -type d -name "__pycache__" -print 2>/dev/null
else
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    echo "  Done."
fi

# ---------- 2. pytest 缓存 ----------
echo "[2/7] .pytest_cache..."
if [ "$DRY_RUN" == "--dry-run" ]; then
    find . -type d -name ".pytest_cache" -print 2>/dev/null
else
    find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
    echo "  Done."
fi

# ---------- 3. 生成的 SVG 输出（保留核心 5 个样例 + .gitkeep） ----------
echo "[3/7] outputs/ 中自动生成的文件（保留 5 个核心样例 + .gitkeep）..."
if [ "$DRY_RUN" == "--dry-run" ]; then
    echo "  outputs/svg/ 中非样例的 SVG："
    find outputs/svg -type f -name "*.svg" ! -name "llm_principle.svg" ! -name "word_embedding.svg" ! -name "sysu_history.svg" ! -name "coffee_chain.svg" ! -name "video_ratio.svg" 2>/dev/null
    echo "  outputs/svg/ 中的 .gitkeep："
    find outputs/svg -name ".gitkeep" -print 2>/dev/null || echo "    (none)"
    echo "  outputs/html/ 中的 .gitkeep："
    find outputs/html -name ".gitkeep" -print 2>/dev/null || echo "    (none)"
    echo "  outputs/json/ 中的 .gitkeep："
    find outputs/json -name ".gitkeep" -print 2>/dev/null || echo "    (none)"
    echo "  outputs/logs/ 中的 .gitkeep："
    find outputs/logs -name ".gitkeep" -print 2>/dev/null || echo "    (none)"
    echo "  outputs/icons/ 中的 .gitkeep："
    find outputs/icons -name ".gitkeep" -print 2>/dev/null || echo "    (none)"
    echo "  outputs/backgrounds/ 中的 .gitkeep："
    find outputs/backgrounds -name ".gitkeep" -print 2>/dev/null || echo "    (none)"
    echo "  outputs/screenshots/ 中的 .gitkeep："
    find outputs/screenshots -name ".gitkeep" -print 2>/dev/null || echo "    (none)"
else
    # 删除生成的 PNG 截图
    find outputs/screenshots -type f -name "*.png" -delete 2>/dev/null || true
    # 删除生成的背景图
    find outputs/backgrounds -type f -name "*.png" -delete 2>/dev/null || true
    # 删除生成的图标（非 .gitkeep）
    find outputs/icons -type f -name "*.png" -delete 2>/dev/null || true
    # 删除非核心的 SVG（如 frontend 生成的临时 SVG）
    find outputs/svg -type f -name "*.svg" \
        ! -name "llm_principle.svg" \
        ! -name "word_embedding.svg" \
        ! -name "sysu_history.svg" \
        ! -name "coffee_chain.svg" \
        ! -name "video_ratio.svg" \
        -delete 2>/dev/null || true
    # 删除 HTML 预览
    find outputs/html -type f -name "*.html" -delete 2>/dev/null || true
    echo "  Done."
fi

# ---------- 4. JSON 输出日志 ----------
echo "[4/7] outputs/json/ 和 outputs/logs/ 中的评估日志..."
if [ "$DRY_RUN" == "--dry-run" ]; then
    find outputs/json -type f -name "*.json" -print 2>/dev/null || echo "    (none)"
    find outputs/logs -type f -name "*.json" -print 2>/dev/null || echo "    (none)"
    find outputs/logs -type f -name "*.txt" -print 2>/dev/null || echo "    (none)"
else
    find outputs/json -type f -name "*.json" -delete 2>/dev/null || true
    find outputs/logs -type f -name "*.json" -delete 2>/dev/null || true
    find outputs/logs -type f -name "*.txt" -delete 2>/dev/null || true
    echo "  Done."
fi

# ---------- 5. .env（敏感信息，不上传） ----------
echo "[5/7] .env 文件（保留 .env.example）..."
if [ -f .env ] && [ "$DRY_RUN" != "--dry-run" ]; then
    rm -f .env
    echo "  .env 已删除。"
elif [ -f .env ]; then
    echo "  .env 文件存在（将被删除）"
else
    echo "  .env 不存在，跳过。"
fi

# ---------- 6. 杂项缓存 ----------
echo "[6/7] 杂项缓存文件..."
if [ "$DRY_RUN" == "--dry-run" ]; then
    find . -type f -name "*.orig" -print 2>/dev/null || true
    find . -type f -name "*.bak" -print 2>/dev/null || true
    find . -type f -name ".DS_Store" -print 2>/dev/null || true
else
    find . -type f \( -name "*.orig" -o -name "*.bak" -o -name ".DS_Store" \) -delete 2>/dev/null || true
    echo "  Done."
fi

# ---------- 7. 恢复 outputs 中的 .gitkeep ----------
echo "[7/7] 确保 outputs 子目录有 .gitkeep..."
if [ "$DRY_RUN" != "--dry-run" ]; then
    for dir in outputs/svg outputs/html outputs/json outputs/icons outputs/logs outputs/backgrounds outputs/screenshots; do
        mkdir -p "$dir"
        : > "$dir/.gitkeep"
    done
    echo "  Done."
fi

echo ""
echo "=== 清理完成 ==="
echo "建议在 git add 之前先运行: git status"
echo "确认无误后: git add -A && git commit -m \"your message\""
