#!/bin/sh
# Make today's news pack unattended. claude -p researches and writes the JSON
# (web access; file writes limited to build/news; no device access), then this
# script builds and validates the pack itself. Run by passport-news-gen.service.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
APP=$(cd "$HERE/../../.." && pwd)
D=$(date +%F)
NEWS=$APP/build/news
stamp() { date '+%F %T'; }

if [ -s "$NEWS/$D.pack" ]; then
    echo "$(stamp) $D 的新闻包已存在"
    exit 0
fi
echo "$(stamp) 开始生成 $D"
cd "$APP"
"$HOME/.local/bin/claude" -p "$(cat "$HERE/prompt.txt")

Date: $D
Saved preferences:
$(cat "$HOME/.config/passport-news/prefs.json")" \
    --model opus --setting-sources local --no-session-persistence \
    --permission-mode dontAsk --tools "WebSearch,WebFetch,Read,Glob,Grep,Write,Edit,Bash" \
    --allowedTools "WebSearch,WebFetch,Read,Glob,Grep,Edit(./build/news/**),Bash(python3 tools/news/news_pack.py check *)"
python3 tools/news/news_pack.py build "$NEWS/$D.json" -o "$NEWS/$D.pack.part" --preview "$NEWS/$D-preview"
mv "$NEWS/$D.pack.part" "$NEWS/$D.pack"
echo "$(stamp) 生成完成 $D"
