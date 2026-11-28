# -*- coding: utf-8 -*-
"""从机器人下载文件/目录（带重试）。

用法:
    python tools/robot_get.py <远端路径> [本地路径]
例:
    python tools/robot_get.py ~/robot_snapshot.tgz ./robot_snapshot.tgz
"""
import os
import sys
import time

import paramiko

# 连接参数从环境变量读取，默认值对应出厂设置；不要把真实密码写进仓库
HOST = os.environ.get("ROBOT_HOST", "192.168.150.55")
USER = os.environ.get("ROBOT_USER", "nvidia")
PWD = os.environ.get("ROBOT_PWD")
if not PWD:
    raise SystemExit("请先设置环境变量 ROBOT_PWD（机器人 SSH 密码）后再运行")


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    remote = sys.argv[1]
    # SFTP 不解析 ~，手工展开
    if remote.startswith("~"):
        remote = "/home/nvidia" + remote[1:]
    local = sys.argv[2] if len(sys.argv) > 2 else os.path.basename(remote)

    for attempt in range(10):
        try:
            cli = paramiko.SSHClient()
            cli.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            cli.connect(HOST, username=USER, password=PWD, timeout=25,
                        allow_agent=False, look_for_keys=False,
                        banner_timeout=40, auth_timeout=40)
            sftp = cli.open_sftp()
            size = sftp.stat(remote).st_size
            t0 = time.time()
            sftp.get(remote, local)
            sftp.close()
            cli.close()
            got = os.path.getsize(local)
            ok = got == size
            el = time.time() - t0
            print(f"[get] {remote} -> {local}")
            print(f"      {got} B ({got/1048576:.2f} MB), {el:.1f}s, "
                  f"{'大小一致 [OK]' if ok else '大小不一致 [FAIL]'}")
            return 0 if ok else 1
        except Exception as e:
            print(f"    [重试 {attempt+1}/10] {type(e).__name__}: {e}")
            time.sleep(4)
    return 1


if __name__ == "__main__":
    sys.exit(main())
