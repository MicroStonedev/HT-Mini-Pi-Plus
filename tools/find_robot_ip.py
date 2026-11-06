# -*- coding: utf-8 -*-
"""扫描本机所在局域网，找出可疑的机器人主机（RK3588）IP

用法（先让笔记本连上机器人随附的路由器，WiFi 或网线均可）：
    python tools/find_robot_ip.py

原理：
  1. 自动识别本机所有 IPv4 网段（排除 127.x / 169.254.x）
  2. 并发 ping 整个 /24 网段
  3. 对存活 IP 解析 NetBIOS 主机名（ping -a），RK3588 板卡常见主机名 firefly/rk3588/luckfox
  4. 另外直接尝试 mDNS 常见名字（firefly.local 等）
"""
from __future__ import annotations

import concurrent.futures as cf
import re
import socket
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

MDNS_CANDIDATES = ["firefly", "rk3588", "luckfox", "linaro", "ubuntu",
                   "minipi", "robot", "orin", "nx", "firefly-rk3588"]
SUSPECT_HINTS = ("firefly", "rk3588", "luckfox", "robot", "minipi", "linaro")


def local_subnets() -> list[str]:
    """返回本机所有 IPv4 网段前缀，如 ['192.168.1.']"""
    prefixes = set()
    try:
        infos = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
        for info in infos:
            ip = info[4][0]
            if not ip.startswith(("127.", "169.254.")):
                prefixes.add(ip.rsplit(".", 1)[0] + ".")
    except Exception:
        pass
    if not prefixes:  # 主机名解析失败时退回 UDP trick（不需要真的发包）
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            if not ip.startswith(("127.", "169.254.")):
                prefixes.add(ip.rsplit(".", 1)[0] + ".")
        except Exception:
            pass
    return sorted(prefixes)


def ping_ok(ip: str, timeout_ms: int = 300) -> bool:
    # 中文 Windows 的 ping 输出是 GBK，不能按 text=True 解码——按字节判断
    r = subprocess.run(["ping", "-n", "1", "-w", str(timeout_ms), ip],
                       capture_output=True)
    return r.returncode == 0 or b"TTL=" in r.stdout


def hostname_of(ip: str) -> str:
    """Windows: ping -a 会带 NetBIOS 名字（输出 GBK，宽松解码）"""
    try:
        r = subprocess.run(["ping", "-a", "-n", "1", "-w", "300", ip],
                           capture_output=True, timeout=3)
        out = r.stdout.decode("gbk", errors="ignore")
        m = re.search(r"Pinging\s+([^\s\[]+)\s*\[", out) or \
            re.search(r"正在 Ping\s+([^\s\[]+)\s*\[", out)
        if m and not re.fullmatch(r"[\d.]+", m.group(1)):
            return m.group(1)
    except Exception:
        pass
    try:  # 反向 DNS（很多时候没用，但试一下不亏）
        return socket.gethostbyaddr(ip)[0]
    except Exception:
        return "-"


def main() -> None:
    subs = local_subnets()
    if not subs:
        print("[!] 没找到可用的局域网接口——请确认笔记本已连上路由器")
        return
    print(f"[*] 本机网段: {', '.join('/24 ' + s + '0' for s in subs)}")

    # --- mDNS 直查（最快路径） ---
    print("\n[*] 尝试 mDNS 常见主机名 ...")
    mdns_hit = False
    for name in MDNS_CANDIDATES:
        try:
            ip = socket.gethostbyname(f"{name}.local")
            print(f"    [mDNS] {name}.local -> {ip}")
            mdns_hit = True
        except Exception:
            pass
    if not mdns_hit:
        print("    (无命中，继续网段扫描)")

    # --- 网段扫描 ---
    targets = [f"{pre}{i}" for pre in subs for i in range(1, 255)]
    alive: list[str] = []
    with cf.ThreadPoolExecutor(max_workers=100) as ex:
        for ip, ok in zip(targets, ex.map(ping_ok, targets)):
            if ok:
                alive.append(ip)
    if not alive:
        print("[!] 网段内没有存活主机。检查：笔记本和机器人是否连的同一路由器")
        return
    print(f"\n[*] 存活主机 {len(alive)} 个，解析主机名 ...\n")
    print(f"    {'IP':<16} {'主机名':<24} 备注")
    print("    " + "-" * 56)
    for ip in alive:
        h = hostname_of(ip)
        note = ""
        if any(k in h.lower() for k in SUSPECT_HINTS):
            note = "<<< 很可能是机器人(RK3588)"
        elif h != "-":
            note = "(有名字，可对照)"
        print(f"    {ip:<16} {h:<24} {note}")

    print("\n提示:")
    print("  · RK3588 板卡出厂主机名常见为 firefly / rk3588 / luckfox")
    print("  · 找到候选后验证: ssh <用户名>@<IP>  （账号密码问高擎或看官方文档）")
    print("  · 路由器后台(网关IP, 一般 192.168.1.1/192.168.0.1)的设备列表也能直接看")


if __name__ == "__main__":
    main()
