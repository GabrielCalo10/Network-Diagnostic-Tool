import argparse
import platform
import shutil
import socket
import subprocess

WINDOWS = platform.system() == "Windows"


def run(cmd, timeout=30):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           errors="replace", timeout=timeout)
        return p.returncode, p.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def powershell(command):
    return run(["powershell", "-NoProfile", "-Command", command])[1].split()


def ip_config():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))  # picks a route, sends nothing
            local_ip = s.getsockname()[0]
    except OSError:
        local_ip = "none"

    if WINDOWS:
        dns = powershell("(Get-DnsClientServerAddress -AddressFamily IPv4).ServerAddresses")
        gateway = powershell("(Get-NetRoute -DestinationPrefix '0.0.0.0/0').NextHop")
    else:
        try:
            with open("/etc/resolv.conf") as f:
                dns = [line.split()[1] for line in f if line.startswith("nameserver")]
        except OSError:
            dns = []
        if platform.system() == "Darwin":  # macOS
            out = run(["route", "-n", "get", "default"])[1]
            gateway = [l.split()[1] for l in out.splitlines() if "gateway:" in l]
        else:  # Linux
            out = run(["ip", "route", "show", "default"])[1].split()
            gateway = [out[out.index("via") + 1]] if "via" in out else []

    return {
        "Hostname": socket.gethostname(),
        "Local IP": local_ip,
        "DNS servers": ", ".join(dict.fromkeys(dns)) or "not found",
        "Gateway": ", ".join(dict.fromkeys(gateway)) or "not found",
    }
