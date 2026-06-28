#!/bin/bash
# Surge.sh 统计数据采集脚本
# 用法:
#   ./check_surge.sh usage    — surge usage（建议每小时跑一次）
#   ./check_surge.sh traffic  — surge traffic（建议每天跑一次）

DOMAIN="pali.mysticalpower.uk"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
OUT_DIR="$SCRIPT_DIR/data"
mkdir -p "$OUT_DIR"

VENV_PYTHON="$SCRIPT_DIR/.venv/bin/python3"

case "$1" in
  usage)
    TIMESTAMP=$(date +"%Y%m%d_%H%M")
    OUT_FILE="$OUT_DIR/pali_usage_${TIMESTAMP}.txt"
    surge usage "$DOMAIN" > "$OUT_FILE" 2>&1
    echo "✅ usage saved to $OUT_FILE"
    "$VENV_PYTHON" -c "from app.database import init_db; import asyncio; asyncio.run(init_db())"
    "$VENV_PYTHON" -m app.cli
    echo "   imported to SQLite"
    ;;
  traffic)
    TIMESTAMP=$(date +"%Y%m%d_%H%M")
    OUT_FILE="$OUT_DIR/pali_traffic_${TIMESTAMP}.txt"
    surge traffic "$DOMAIN" > "$OUT_FILE" 2>&1
    echo "✅ traffic saved to $OUT_FILE"
    "$VENV_PYTHON" -m app.cli
    echo "   imported to SQLite"
    ;;
  *)
    echo "用法: $0 {usage|traffic}"
    echo "  usage    — 采集带宽使用数据（建议每小时）"
    echo "  traffic  — 采集流量访问数据（建议每天）"
    exit 1
    ;;
esac
