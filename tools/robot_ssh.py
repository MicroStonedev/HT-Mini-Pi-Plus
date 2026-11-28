# -*- coding: utf-8 -*-
"""机器人主机只读命令执行器（paramiko + 密码，不改机器人任何东西）

用法:
    python tools/robot_ssh.py "ls -la /CYP/Projects/instinct_onboard"
    python tools/robot_ssh.py "cat /CYP/Projects/instinct_onboard/README.md"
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

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def run(cmd: str, timeout: int = 30) -> int:
    cli = paramiko.SSHClient()
    cli.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    cli.connect(HOST, username=USER, password=PWD, timeout=8,
                allow_agent=False, look_for_keys=False)
    try:
        _, out, err = cli.exec_command(cmd, timeout=timeout)
        o = out.read().decode("utf-8", errors="replace")
        e = err.read().decode("utf-8", errors="replace")
        rc = out.channel.recv_exit_status()
        if o:
            print(o, end="" if o.endswith("\n") else "\n")
        if e:
            print("[stderr]", e, end="" if e.endswith("\n") else "\n")
        return rc
    finally:
        cli.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: python tools/robot_ssh.py <command>")
        sys.exit(2)
    sys.exit(run(sys.argv[1]))
