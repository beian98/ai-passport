# 海报新闻 · FoloToy AI Passport

把股票、金融、科技、政策、经济新闻做成一张张海报式新闻卡：大标题、一张配图和一句 AI 判断，
几分钟读完一条。再往里翻，是新闻概览和产业链、商业应用、中长期三页 AI 分析，每页列出利好与
挑战行业。内置 20 条内容，不联网也能读；每天的新内容由 Claude 按你的偏好检索汇总，再经 USB-C
写入设备。

> AI 分析仅供参考，不构成投资建议。

## 操作

| 按键 | 作用 |
| --- | --- |
| UP / DOWN 短按 | 上一条 / 下一条新闻（循环），总是回到该条的海报页；快速双击算两步 |
| OK 短按 | 海报 → 新闻概览 → 产业链 → 商业应用 → 中长期 → 回到海报 |
| OK 长按 | 直接回到当前新闻的海报页 |

开机先显示约 2 秒启动页：数据来源（「每日更新」或「内置新闻」）、数据日期和条数，任意键跳过。

## 页面

- **海报**：上方 240 × 112 配图，左上角分类标签，右上角电量；24 px 粗体大标题（最多 3 行）；
  带倾向色边的「AI 判断」框（红 ▲ 偏利好、绿 ▼ 偏承压、黄 ● 中性，沿用 A 股红涨绿跌）；
  底部来源、日期和「07/20」序号。
- **新闻概览**：分类色页眉、标题和不超过 8 行的事实摘要。
- **产业链 / 商业应用 / 中长期**：一段分析，下面两栏分别列出最多 4 个「▲ 利好」和「▼ 挑战」行业。

所有中文使用自带的 GB2312 全字库（16 px 常规体、24 px 粗体，Noto Sans CJK SC 生成），
见 [`assets/README.zh_CN.md`](assets/README.zh_CN.md)。

## 每日更新

在 Claude Code 里说「生成今天的新闻卡」，按
[`skills/passport-news-daily`](skills/passport-news-daily/SKILL.zh_CN.md) 执行：询问偏好 → 检索核实 →
写 JSON → `tools/news/news_pack.py build` 校验字表与版面并生成数据包 → 经你同意后
`tools/news/news_pack.py push` 通过 USB-C 写入。写入只改 `news` 分区，不动应用与 NVS；板子随后自动重启。
数据包损坏或为空时自动退回内置 20 条，启动页会注明。

### 在 Linux 主机上自动同步（可选）

[`tools/news/autosync`](tools/news/autosync) 让一台常开的 Linux 主机（systemd 用户服务、已登录的 Claude Code、
`esptool`）接手每日更新：

- `passport-news-gen.timer` 每天 07:30 运行 `gen.sh`：`claude -p` 按偏好检索并写 JSON（只能写 `build/news`，
  不碰设备），脚本自己 `build` 校验后生成当天的包。
- 板子插入时，它的 `/dev/serial/by-id/...` 设备单元拉起 `passport-news-sync.service`；新包生成后也会拉起一次。
  `sync.py` 只处理 `~/.config/passport-news/boards` 里登记的 USB 序列号，先用一次 `verify_flash` 核对
  分区表（`~/.config/passport-news/partition-table.bin`）和 `news` 分区：已是最新就跳过，否则写入。
  每次核对和写入都会让板子重启一下；当天的包还没生成时会顺带启动生成。
- 安装：把应用放在 `~/passport-news/app`，单元文件复制到 `~/.config/systemd/user/`，在板子设备单元的
  `.wants` 目录里链接 `passport-news-sync.service`，再启用定时器。日志在 `~/passport-news/logs/`。
  用户服务要能打开串口：账号加入 `dialout` 后需重启（开了 linger 的用户管理器不会自己拿到新组），
  或用 udev 规则把这块板子的串口 `OWNER` 设为该账号。

## 构建与刷写

需要 ESP-IDF 5.5.3（见 [环境准备](docs/development/engineering/environment-setup.zh_CN.md)）。

```bash
./tools/validate.sh
```

完整门禁会生成 `build/FoloToy-AI-Passport-full.bin`，用 esptool 从 `0x0` 整体写入即可。合并镜像
只覆盖到应用末尾：NVS 和 PHY 区会被重置，`news` 分区（0x5d0000 起）不在镜像范围内，已写入的
每日数据包会保留。

分区：`nvs` 0x9000、`phy_init` 0xf000、`factory` 0x10000（5.75 MB）、`news` 0x5d0000（2.19 MB，
自定义子类型 0x40）。

## 代码结构

| 路径 | 内容 |
| --- | --- |
| `main/main.c` | 启动、选择数据包、按键入队、电量刷新 |
| `main/news_pack.c` | 数据包解析与 CRC 校验（纯 C，主机测试） |
| `main/news_nav.c` | 翻页状态机（纯 C，主机测试） |
| `main/news_ui.c` | 海报、概览、分析页与启动页 |
| `tools/news/` | 字库生成、插画绘制、打包 / 校验 / 写入工具 |
| `assets/news/` | 内置 20 条新闻的 JSON 与生成的数据包 |

开发规范见 [`AGENTS.zh_CN.md`](AGENTS.zh_CN.md)。
