# -*- coding: utf-8 -*-
"""部署包断点续传上传器（对付真机不稳定的 AIC8800 WiFi）。

特性:
  - 每个文件按 32KB 块上传, 记录远端已收字节数
  - 连接断开自动重连, 从远端已有大小继续(append), 不用从 0 重来
  - 全部传完后回读比对大小+内容哈希, 确保字节一致
用法:
    python tools/robot_put.py            # 上传整个 deploy_piplus_walk 到 ~/deploy_piplus_walk
"""
from __future__ import annotations

import hashlib
import os
import sys
import time

import paramiko

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# 连接参数从环境变量读取，默认值对应出厂设置；不要把真实密码写进仓库
HOST = os.environ.get("ROBOT_HOST", "192.168.150.55")
USER = os.environ.get("ROBOT_USER", "nvidia")
PWD = os.environ.get("ROBOT_PWD")
if not PWD:
    raise SystemExit("请先设置环境变量 ROBOT_PWD（机器人 SSH 密码）后再运行")
LOCAL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "deploy_piplus_walk")
REMOTE_DIR = "/home/nvidia/deploy_piplus_walk"
CHUNK = 32 * 1024
RETRY_WAIT = 5.0
MAX_TOTAL_TIME = 20 * 60  # 总超时 20 分钟

FILES = [
    ("params/env.yaml", "params/env.yaml"),
    ("joint_order.py", "joint_order.py"),
    ("run_piplus_walk.py", "run_piplus_walk.py"),
    ("README_DEPLOY.md", "README_DEPLOY.md"),
    ("exported/actor.onnx", "exported/actor.onnx"),  # 大文件放最后
]


def connect() -> paramiko.SSHClient:
    cli = paramiko.SSHClient()
    cli.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    cli.connect(HOST, username=USER, password=PWD, timeout=30,
                allow_agent=False, look_for_keys=False,
                banner_timeout=30, auth_timeout=30)
    return cli


def md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def upload_file(cli, local_rel: str, remote_rel: str) -> bool:
    local = os.path.join(LOCAL_DIR, local_rel)
    remote = f"{REMOTE_DIR}/{remote_rel}"
    total = os.path.getsize(local)
    sftp = cli.open_sftp()

    # 确保远端目录
    rdir = os.path.dirname(remote)
    try:
        sftp.stat(rdir)
    except FileNotFoundError:
        cli.exec_command(f"mkdir -p {rdir}")[1].channel.recv_exit_status()

    try:
        remote_size = sftp.stat(remote).st_size
    except FileNotFoundError:
        remote_size = 0
    if remote_size > total:  # 远端比本地还大(残损), 重传
        sftp.remove(remote)
        remote_size = 0
    confirmed = remote_size  # 已确认写入的边界; 块写失败后回退到此

    t0 = time.time()
    with open(local, "rb") as f:
        while confirmed < total:
            f.seek(confirmed)
            chunk = f.read(CHUNK)
            if not chunk:
                break
            for attempt in range(200):
                try:
                    with sftp.open(remote, "r+b" if _exists(sftp, remote) else "wb") as rf:
                        rf.set_pipelined(False)
                        rf.seek(confirmed)          # 显式定位, 不靠 append 语义
                        rf.write(chunk)
                        rf.flush()
                    # 写入后回查大小, 防止"写了半块"被当成完成
                    got = sftp.stat(remote).st_size
                    if got != confirmed + len(chunk):
                        sftp.truncate(remote, confirmed)  # 回退到上一个确认边界
                        raise IOError(f"块不完整(远端 {got} != 期望 {confirmed + len(chunk)})")
                    break
                except Exception as e:
                    print(f"    [断] {e.__class__.__name__}: {str(e)[:60]} | "
                          f"已确认 {confirmed}/{total} — {RETRY_WAIT}s 后重连", flush=True)
                    time.sleep(RETRY_WAIT)
                    try:
                        sftp.close()
                    except Exception:
                        pass
                    try:
                        cli.close()
                    except Exception:
                        pass
                    cli = connect_retry(max_attempts=12)
                    sftp = cli.open_sftp()
                    # 重连后按远端实际大小重新对齐确认边界
                    try:
                        rsz = sftp.stat(remote).st_size
                    except Exception:
                        rsz = 0
                    if rsz != confirmed:
                        sftp.truncate(remote, min(rsz, confirmed))
            else:
                raise RuntimeError("重连 200 次仍失败")
            confirmed += len(chunk)
            el = max(time.time() - t0, 1e-6)
            print(f"    {local_rel}: {confirmed}/{total} ({confirmed / total * 100:.0f}%) "
                  f"{el:.0f}s", flush=True)
    try:
        sftp.close()
    except Exception:
        pass

    # 校验: 远端回读哈希
    sftp = cli.open_sftp()
    with sftp.open(remote, "rb") as rf:
        got = b""
        while True:
            b = rf.read(CHUNK)
            if not b:
                break
            got += b
    with open(local, "rb") as f:
        want = f.read()
    ok = len(got) == total and md5(got) == md5(want)
    print(f"    {local_rel}: {'[OK] 字节一致' if ok else '[FAIL] 校验失败!'} "
          f"({total} B, md5 {md5(want)[:8]}...)", flush=True)
    return ok


def _exists(sftp, path: str) -> bool:
    try:
        sftp.stat(path)
        return True
    except FileNotFoundError:
        return False


def connect_retry(max_attempts: int = 30, wait: float = 5.0) -> paramiko.SSHClient:
    """首连也要重试: 高丢包下 TCP 握手常直接超时。"""
    last = None
    for i in range(max_attempts):
        try:
            return connect()
        except Exception as e:
            last = e
            print(f"    [连不上 {i + 1}/{max_attempts}] {e.__class__.__name__}: {e} — {wait}s 后重试")
            time.sleep(wait)
    raise RuntimeError(f"连续 {max_attempts} 次连接失败: {last}")


def main() -> int:
    start = time.time()
    print(f"[put] {LOCAL_DIR} -> {HOST}:{REMOTE_DIR} (断点续传模式)")
    cli = connect_retry()
    print("[put] 已连接")
    all_ok = True
    for local_rel, remote_rel in FILES:
        for attempt in range(20):
            try:
                all_ok &= upload_file(cli, local_rel, remote_rel)
                break
            except Exception as e:
                if time.time() - start > MAX_TOTAL_TIME:
                    print(f"[abort] 总超时: {e}")
                    return 1
                print(f"    [重试 {attempt + 1}] {e.__class__.__name__}: {e}")
                time.sleep(RETRY_WAIT)
                try:
                    cli.close()
                except Exception:
                    pass
                cli = connect_retry(max_attempts=6)
        else:
            return 1
    print("[done] 全部上传并校验通过" if all_ok else "[done] 有文件校验失败, 需重跑")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
