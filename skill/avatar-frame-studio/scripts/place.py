"""把 ImageGen 返回的 localPath 归位为 raw/pNN/v5.png（目录内 mtime 最新图）。"""
import sys
import os
import shutil
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

wid = sys.argv[1].strip()
src = Path(sys.argv[2].strip().replace("\\", "/"))
root = Path(__file__).resolve().parent.parent
d = root / "_tmp" / "raw" / f"p{wid}"

if not src.is_file():
    print(f"{wid}: FAIL 源文件不存在 -> {src}")
    sys.exit(1)

d.mkdir(parents=True, exist_ok=True)
# 不删除旧文件：Windows 上偶发 safe-delete 锁超时导致归位失败。
# 写独立的 v5.png 并刷新 mtime，find_raw 取目录内 mtime 最新的一张，天然选中本轮新图。
dst = d / "v5.png"
shutil.copy2(src, dst)
os.utime(dst, None)

all_files = [p for p in d.iterdir() if p.is_file()]
newest = max(all_files, key=lambda x: x.stat().st_mtime)
ok = dst.is_file() and dst.stat().st_size > 100_000 and newest == dst
print(f"{wid}: {'OK' if ok else 'FAIL'} -> {dst.name} "
      f"({dst.stat().st_size} bytes), dir={[p.name for p in all_files]}")
sys.exit(0 if ok else 1)
