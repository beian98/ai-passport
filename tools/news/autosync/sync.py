#!/usr/bin/env python3
"""Write the newest news pack to a poster-news board when it is plugged in.

Run by passport-news-sync.service, which the board's /dev/serial/by-id device
unit wants and which passport-news-gen.service starts after a new pack. Only
boards whose USB serial is listed in ~/.config/passport-news/boards are
touched. One verify_flash checks that the board has the news firmware's
partition table (~/.config/passport-news/partition-table.bin) and whether its
news partition already holds the newest pack; the pack is written only when it
does not. Each esptool call resets the board. If today's pack is missing, this
also starts passport-news-gen.service, which runs this script again when done.
"""

from __future__ import annotations

import datetime
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from news_pack import ROOT, check_pack, esptool_cmd, news_partition  # noqa: E402

CONF = Path.home() / ".config" / "passport-news"
NEWS = ROOT / "build" / "news"
BYID = "/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_{}-if00"
PACK_RE = re.compile(r"\d{4}-\d{2}-\d{2}\.pack")


def log(msg: str) -> None:
    print(f"{datetime.datetime.now():%F %T} {msg}", flush=True)


def esptool(port: str, *args: str) -> tuple[int, str]:
    """Run esptool, retrying while the port is busy (ModemManager probe) or the board boots."""
    cmd = esptool_cmd() + ["--chip", "esp32c3", "-p", port, "-b", "460800",
                           "--before", "default_reset", "--after", "hard_reset", *args]
    for _ in range(3):
        r = subprocess.run(cmd, capture_output=True, text=True)
        out = r.stdout + r.stderr
        if "Chip is" in out:
            break
        time.sleep(5)
    return r.returncode, out


def sync(port: str, pack: Path, offset: int, table: Path) -> int:
    name = Path(port).name
    code, out = esptool(port, "verify_flash", "0x8000", str(table), hex(offset), str(pack))
    results = re.findall(r"-- verify (OK|FAILED)", out)
    if len(results) != 2:
        log(f"{name}: 连接或读取失败（esptool 退出码 {code}）\n{out[-800:]}")
        return 1
    if results[0] != "OK":
        log(f"{name}: 分区表和海报新闻固件不一致，不写入")
        return 1
    if results[1] == "OK":
        log(f"{name}: 板子上已是最新（{pack.stem}）")
        return 0
    code, out = esptool(port, "write_flash", hex(offset), str(pack))
    if code or "Hash of data verified" not in out:
        log(f"{name}: 写入失败（esptool 退出码 {code}）\n{out[-800:]}")
        return 1
    log(f"{name}: 已写入 {pack.name}，板子已重启")
    return 0


def main() -> int:
    if not (NEWS / f"{datetime.date.today():%F}.pack").exists():
        subprocess.run(["systemctl", "--user", "start", "--no-block", "passport-news-gen.service"])
    boards = CONF / "boards"
    serials = boards.read_text(encoding="utf-8").split() if boards.exists() else []
    ports = [p for p in (BYID.format(s) for s in serials) if Path(p).exists()]
    packs = sorted(p for p in NEWS.glob("*.pack") if PACK_RE.fullmatch(p.name))
    if not ports or not packs:
        log("没有接入已登记的板子" if not ports else "还没有新闻包")
        return 0
    offset, size = news_partition()
    check_pack(packs[-1].read_bytes(), size)
    return max(sync(port, packs[-1], offset, CONF / "partition-table.bin") for port in ports)


if __name__ == "__main__":
    sys.exit(main())
