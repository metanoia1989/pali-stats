# pali-stats

[pali.mysticalpower.uk](https://pali.mysticalpower.uk) 的 Surge.sh 统计面板。

## 目录结构

```
pali-stats/
├── check_surge.sh           # 数据采集脚本（crontab）
├── com.user.pali-stats.plist # macOS 自启服务配置
├── app/
│   ├── main.py              # FastAPI Web 服务器
│   ├── parser.py            # 文本解析器
│   ├── database.py          # SQLite 数据库
│   ├── cli.py               # 数据导入 CLI
│   └── templates/
│       └── index.html       # ECharts 仪表盘
├── data/                    # 原始采集文本
├── stats.db                 # SQLite 数据库
├── server.log               # 服务运行日志
└── pyproject.toml
```

## 数据采集（crontab 自动执行）

| 命令 | 频率 | 说明 |
|------|------|------|
| `surge usage pali.mysticalpower.uk` | 每小时（17 分） | 带宽使用、文件排行 |
| `surge traffic pali.mysticalpower.uk` | 每天 4:22 | 访问量、404 统计 |

采集后自动解析导入 SQLite。手动触发：

```bash
cd ~/WorkSpace/pali-stats
.venv/bin/python -m app.cli
```

## Web 服务

### 手动启动

```bash
cd ~/WorkSpace/pali-stats
uv run uvicorn app.main:app --host 127.0.0.1 --port 8001
```

访问 http://127.0.0.1:8001

### macOS 开机自启（LaunchAgent）

```bash
# ── 安装（注册并启动）──
cp com.user.pali-stats.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.user.pali-stats.plist

# ── 停止 ──
launchctl stop com.user.pali-stats

# ── 启动 ──
launchctl start com.user.pali-stats

# ── 查看状态 ──
launchctl list | grep pali-stats

# ── 卸载（停止并移除自启）──
launchctl unload ~/Library/LaunchAgents/com.user.pali-stats.plist
```

### 查看日志

```bash
tail -f ~/WorkSpace/pali-stats/server.log
```
