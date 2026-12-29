# antigravity-reset-notifier

通过 GitHub Actions 每 30 分钟检查一次 [Antigravity 重置雷达](https://yidinghuiziyou.com/ai/antigravity-reset/)，有新的额度重置或预告时自动推送到企业微信群机器人。

## 使用方法

1. Fork 本仓库。
2. 在企业微信群添加一个群机器人，拿到 Webhook 地址。
3. 在仓库的 **Settings → Secrets and variables → Actions** 中添加名为 `WECOM_WEBHOOK_URL` 的 Secret，值为上述 Webhook 地址。
4. 进入 **Actions → Antigravity reset notifier → Run workflow** 手动运行一次（首次运行只会生成 `state.json` 基线，不会把历史记录全推一遍；勾选「测试推送最新一条记录」可立即验证推送效果）。

之后每 30 分钟会自动检查一次，出现新记录时推送并更新 `state.json`。

## 本地调试

需要 Python 3.11+，无第三方依赖：

```bash
# 终端预览最新一条推送内容（不发消息、不改 state.json）
python3 notifier.py --test-latest --dry-run

# 运行单元测试
python3 -m unittest discover -s tests -v
```

默认推送 `reset`（额度重置）和 `preview`（预告），可通过环境变量 `ALLOWED_KINDS` 调整（例如 `reset` 或 `reset,preview,partial`）。

## 致谢

数据与中文整理全部来自独立开发者 **一定会自由（[@JTao1994](https://x.com/JTao1994)）** 维护的 [Antigravity 重置雷达](https://yidinghuiziyou.com/ai/antigravity-reset/)，原始公告来自 Varun Mohan（[@_mohansolo](https://x.com/_mohansolo)）。非常感谢原站持续整理与开源友好的页面展示，完整日历与历史统计请直接访问原站查看。
