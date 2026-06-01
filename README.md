# 回访检查

企业微信在线表格列填写检查工具。连接已登录的 Chrome 浏览器，后台提取全量数据（绕过筛选），统计每列的填写情况。

## 前提

- Chrome 运行时需开启远程调试：`--remote-debugging-port=9222`
- Python 3 + Playwright

## 安装

```bash
pip install playwright
```

## 使用

```bash
python3 scripts/check_column.py "<表格URL>" "<列名>"
```

## 示例

```bash
# 检查回访结果
python3 scripts/check_column.py "https://doc.weixin.qq.com/sheet/..." "回访结果"

# 检查跟进状态
python3 scripts/check_column.py "https://doc.weixin.qq.com/sheet/..." "跟进状态"
```

## Claude Code 技能

将此目录放入 `~/.claude/skills/` 后，可在 Claude Code 中直接使用 `/回访检查` 命令。
