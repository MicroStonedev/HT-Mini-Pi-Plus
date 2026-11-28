# -*- coding: utf-8 -*-
"""在机器人上执行一条命令（避免 bash 引号嵌套问题）。

用法:
    python tools/robot_run.py "pkill -f hightorque_midware"
"""
import os
import sys

import paramiko

# 连接参数从环境变量读取，默认值对应出厂设置；不要把真实密码写进仓库
HOST = os.environ.get("ROBOT_HOST", "192.168.150.55")
USER = os.environ.get("ROBOT_USER", "nvidia")
PWD = os.environ.get("ROBOT_PWD")
if not PWD:
    raise SystemExit("请先设置环境变量 ROBOT_PWD（机器人 SSH 密码）后再运行")


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python tools/robot_run.py <command>")
        return 2
    cmd = sys.argv[1]
    cli = paramiko.SSHClient()
    cli.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    cli.connect(HOST, username=USER, password=PWD, timeout=20,
                allow_agent=False, look_for_keys=False)
    try:
        _, out, err = cli.exec_command(cmd, timeout=60)
        o = out.read().decode("utf-8", errors="replace").strip()
        e = err.read().decode("utf-8", errors="replace").strip()
        rc = out.channel.recv_exit_status()
        if o:
            print(o)
        if e:
            print("[stderr]", e[:400])
        return rc
    finally:
        cli.close()


if __name__ == "__main__":
    sys.exit(main())
