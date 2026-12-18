---
name: passport-news-daily
description: 为「海报新闻」AI Passport 固件制作当天的新闻卡——询问用户偏好，检索并汇总股票、金融、科技、政策、经济新闻，生成通过校验的数据包，经用户同意后通过 USB-C 写入设备。用于“生成今天的新闻卡”“更新新闻卡”或每日新闻刷新；不用于修改固件。
---

<p align="right"><strong>简体中文</strong> · <a href="SKILL.md">English</a></p>

# AI Passport 每日新闻卡

在新闻卡固件分支的仓库根目录执行（`git rev-parse --show-toplevel`）。设备显示 `news`
分区里的数据包；该分区为空或无效时退回 20 条内置新闻。

## 1. 偏好

若存在 `~/.config/passport-news/prefs.json`（放在仓库之外），先展示已保存的选择并询问是否沿用；
否则在一轮提问里询问：

- 关注领域（多选）：A 股、港股、美股、宏观数据、政策、AI 与芯片、新能源与汽车、消费、地产、其他。
- 条数（默认 20，最多 99）及分类配比。
- 国内、海外或均衡；时间范围（默认最近 48 小时）。
- 想重点跟踪或回避的行业、主题。

把回答写回同一文件。偏好只用来选题，不能变成针对个人的买卖建议。

## 2. 检索

使用网页搜索与抓取。每条新闻至少打开一个可靠来源（官方发布、新华社、央视、财新、第一财经、
证券时报、21 世纪经济报道、路透、彭博、CNBC、FT、WSJ），核对日期和每个数字；无法核实的条目
直接放弃。用自己的话写，不照抄原文句子。

## 3. 写 JSON

写入 `build/news/<YYYY-MM-DD>.json`（`build/` 已被 git 忽略）：

```json
{
  "date": "2026-12-16",
  "items": [{
    "category": "科技",
    "title": "海报大标题",
    "verdict": "一句话 AI 判断",
    "stance": "positive",
    "summary": "带关键数字的客观概览",
    "source": "路透社",
    "date": "12-15",
    "url": "https://...（供复核，不上屏）",
    "motif": "chip",
    "pages": {
      "chain":    {"text": "产业链视角", "good": ["光模块"], "risk": ["传统IDC"]},
      "business": {"text": "商业应用视角", "good": ["..."], "risk": ["..."]},
      "long":     {"text": "中长期（1–3 年）视角", "good": ["..."], "risk": ["..."]}
    }
  }]
}
```

- `category`：股票、金融、科技、政策、经济各有强调色（其他为灰色）；可用 `"accent": "#RRGGBB"` 覆盖。
- `stance`：`positive`、`neutral` 或 `negative`（对相关行业的影响）。
- `motif`：chip、candles_up、candles_down、battery、robot、building、globe、coins、car、rocket、
  server、factory、pill、house、oil、ship。也可以用 `"image": "path.png"`（相对 JSON）换成你有权
  使用的图片。
- `good` / `risk`：各 1–4 个行业名，不得写具体股票。
- 版面限制由工具检查：标题 3 行（约 24 字）、判断 2 行（约 22 字）、概览 8 行（约 100 字）、
  每页分析 4 行（约 50 字）、每个行业 5 个字、来源加日期 1 行。
- 字符必须在 `assets/fonts/news_charset.txt` 中（ASCII、GB2312 和少量符号）。遇到生僻字请改写措辞。

## 4. 打包与检查

```bash
python3 tools/news/news_pack.py build build/news/2026-12-16.json -o build/news/2026-12-16.pack --preview build/news/2026-12-16-preview
```

逐条改写文字修正报出的问题，再次运行直到通过。查看 `build/news/<日期>-preview/sheet.png`，
再把标题、日期和倾向列表给用户过目。

## 5. 写入设备（每次都要用户同意）

写入前先征得同意。用 `ls /dev/cu.usbmodem*` 检查设备；找不到就请用户开机并用支持数据传输的
USB-C 线连接电脑。在已激活的 ESP-IDF 环境（或 `pip install esptool` 之后）执行：

```bash
python3 tools/news/news_pack.py push build/news/2026-12-16.pack
```

该命令只写 `news` 分区（不动应用和 NVS），随后复位板子；启动页应显示“每日更新”和数据包日期。
有多个串口时加 `--port <设备>`；加 `--dry-run` 只打印命令。若启动页显示“内置新闻（更新包无效）”，
重新打包并写入。

最后汇报写入了哪些新闻、用了哪些来源，并说明分析是 AI 观点，不构成投资建议。
