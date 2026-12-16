#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reproduce.py — 复现入口：驱动 terminology_audit.py 真实跑满三个案例。

被 verifier 复跑时，从本脚本所在位置定位候选根目录，读取自冻结公开任务
public-task/cases/C0X/input.json，把八件套产出写入 run-outputs/C0X/。
仅用标准库，无网络、无随机数；同一输入多次运行产出逐字节一致（时间戳除外）。
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # 候选根目录


def run_case(case_id):
    input_path = os.path.join(ROOT, "public-task", "cases", case_id, "input.json")
    output_dir = os.path.join(ROOT, "run-outputs", case_id)
    script = os.path.join(ROOT, "scripts", "terminology_audit.py")
    if not os.path.exists(script):
        sys.stderr.write("缺少脚本: %s\n" % script)
        return 1
    print("== 复跑 %s == input=%s" % (case_id, input_path))
    return subprocess.call([sys.executable, script, input_path, output_dir])


def main():
    rc = 0
    for case_id in ("C01", "C02", "C03"):
        r = run_case(case_id)
        rc = rc or r
    return rc


if __name__ == "__main__":
    sys.exit(main())