# Antigravity Reset Notifier（企业微信推送）

基于 GitHub Actions 的轻量级 **Antigravity 额度重置企业微信通知工具**。每 30 分钟自动检查一次公开的重置雷达页面，当出现新的「额度重置」或「重置预告」时，通过企业微信群机器人发送 Markdown 卡片提醒。

## 致谢与数据来源

本项目不重复造轮子，也不做任何内容镜像或二次托管，仅在公开页面基础上补充「新公告到达时主动推送到企业微信」的提醒能力：

- **数据与中文整理来源**：[Antigravity 重置雷达 - 一定会自由](https://yidinghuiziyou.com/ai/antigravity-reset/)
- **特别感谢**：非常感谢独立开发者 **一定会自由（[@JTao1994](https://x.com/JTao1994)）** 持续维护 Antigravity 重置雷达，提供每 10 分钟一次的自动化追踪、清晰的事件分类口径与中文摘要，以及完整的重置日历和间隔统计。
- **原始公告来源**：Google Antigravity 负责人 Varun Mohan（[@_mohansolo](https://x.com/_mohansolo)）在 X 发布的公开帖。

每条企业微信通知底部都会附带 **「在 X 查看原帖」** 和 **「打开重置雷达」** 两个直达链接，完整日历与历史统计请直接访问原站查看。默认检查周期设为 30 分钟，保持低频、礼貌访问，尽量不给原站增加负担。

## 特性

- **零第三方依赖**：纯 Python 3.11+ 标准库实现，无需安装任何外部包。
- **24 小时云端免费运行**：直接托管在 GitHub Actions，电脑关机也能第一时间收到提醒。
- **防刷屏与防漏推**：首次运行自动将当前已有记录写入 `state.json` 完成基线初始化，不会把历史记录刷屏推送；后续仅增量推送新事件，若单条推送失败则不记入已发送，下次自动重试。
- **一键测试连通性**：支持在 GitHub Actions 页面手动触发并测试推送最新一条记录。

## 快速上手（3 步）

### 1. Fork 本仓库
点击右上角 **Fork**，将仓库复制到你自己的 GitHub 账号下。

### 2. 配置企业微信群机器人 Webhook
1. 在企业微信的目标群聊（也可以是仅自己一人的内部群）中，点击右上角 **「群机器人」→「添加机器人」**，复制生成的 Webhook 地址。
2. 打开你 Fork 后的 GitHub 仓库，进入 **Settings → Secrets and variables → Actions → New repository secret**：
   - Name：`WECOM_WEBHOOK_URL`
   - Secret：粘贴刚才复制的企业微信机器人 Webhook 地址。

### 3. 启动并测试
1. 进入仓库的 **Actions** 标签页，如提示禁用工作流请先点击启用。
2. 选择 **Antigravity reset notifier** → 点击右侧 **Run workflow**：
   - **首次初始化**：保持 `测试推送最新一条记录` 不勾选，运行一次即可自动生成 `state.json`（只记录基线，不刷屏）。
   - **验证推送效果**：勾选 `测试推送最新一条记录` 再运行一次，几秒内就能在企业微信群收到最新一条重置记录的卡片通知（不会修改 `state.json`）。
3. 之后工作流会每 30 分钟自动检查一次，有新重置或预告时立即推送。

## 本地运行与调试

```bash
# 运行单元测试
python3 -m unittest discover -s tests -v

# 仅在终端预览最新一条推送内容（不发网络请求、不写 state.json）
python3 notifier.py --test-latest --dry-run

# 发送最新一条真实测试消息到企业微信（不写 state.json）
WECOM_WEBHOOK_URL="你的企业微信Webhook地址" python3 notifier.py --test-latest
```

### 可选环境变量

| 变量名 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `WECOM_WEBHOOK_URL` | 无（必填） | 企业微信群机器人 Webhook URL |
| `ALLOWED_KINDS` | `reset,preview` | 允许推送的事件类型，可选 `reset`（额度重置）、`preview`（预告）、`partial`（部分重置），逗号分隔 |
| `RADAR_URL` | `https://yidinghuiziyou.com/ai/antigravity-reset/` | 重置雷达页面地址 |

## 免责声明

本项目与 Google、Antigravity 及原重置雷达站点均无官方从属关系，仅作为开源的个人提醒小工具。个人账号的实际额度以 Antigravity 客户端内显示为准。
