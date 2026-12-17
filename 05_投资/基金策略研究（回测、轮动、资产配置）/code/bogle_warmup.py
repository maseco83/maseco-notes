# -*- coding: utf-8 -*-
"""只做数据预热：把 POOL 里 12 个标的的价格/全收益序列拉进缓存"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bogle_opportunity_model import POOL, fetch

for name, (p, t, kind) in POOL.items():
    for c in (p, t):
        n = len(fetch(c))
        print(f"{name:10s} {c:8s} rows={n}", flush=True)
        time.sleep(1.2)
print("DONE")
