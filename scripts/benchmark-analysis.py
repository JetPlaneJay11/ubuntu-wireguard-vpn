from pathlib import Path
from datetime import datetime
import re

project = Path(__file__).resolve().parent.parent
results = project / "results"
reports = project / "reports"
reports.mkdir(exist_ok=True)

def throughput(filename):
    text = (results / filename).read_text()

    match = re.search(
        r'([\d.]+)\s+([KMG]?)bits/sec\s+receiver',
        text
    )

    if not match:
        raise ValueError(f"Missing receiver result in {filename}")

    value = float(match.group(1))
    unit = match.group(2)

    return value * {
        "": 0.000001,
        "K": 0.001,
        "M": 1,
        "G": 1000
    }[unit]

def latency(filename):
    text = (results / filename).read_text()

    match = re.search(
        r'=\s*[\d.]+/([\d.]+)/[\d.]+/[\d.]+\s*ms',
        text
    )

    if not match:
        raise ValueError(f"Missing latency result in {filename}")

    return float(match.group(1))

output = []

def log(message=""):
    print(message)
    output.append(message)

log("=" * 56)
log("       WIREGUARD VPN PERFORMANCE ANALYSIS")
log("=" * 56)
log(f"Generated: {datetime.now():%Y-%m-%d %H:%M:%S}")
log("Environment: VirtualBox Ubuntu Home Lab")
log("Protocol: TCP")
log("Throughput test duration: 30 seconds")
log("Latency samples: 50 per test")
log()

for version, start in [("IPv4", 1), ("IPv6", 3)]:

    standard_latency = latency(
        f"{start:02d}-{version}-Standard-Latency.txt"
    )

    vpn_latency = latency(
        f"{start+1:02d}-{version}-WireGuard-Latency.txt"
    )

    standard_speed = throughput(
        f"{start+4:02d}-{version}-Standard-Throughput.txt"
    )

    vpn_speed = throughput(
        f"{start+5:02d}-{version}-WireGuard-Throughput.txt"
    )

    if standard_speed <= 0:
        raise ValueError("Invalid baseline throughput")

    retained = vpn_speed / standard_speed * 100
    reduction = 100 - retained
    added_latency = vpn_latency - standard_latency

    log("-" * 56)
    log(f"{version} PERFORMANCE COMPARISON")
    log("-" * 56)
    log(f"Standard throughput:      {standard_speed:.2f} Mbps")
    log(f"WireGuard throughput:     {vpn_speed:.2f} Mbps")
    log(f"Throughput retained:      {retained:.2f}%")
    log(f"Throughput reduction:     {reduction:.2f}%")
    log(f"Standard latency:         {standard_latency:.3f} ms")
    log(f"WireGuard latency:        {vpn_latency:.3f} ms")
    log(f"Additional latency:       {added_latency:.3f} ms")
    log()

log("=" * 56)
log("PASS: All eight benchmark files processed.")
log("Results reflect this virtual lab and individual test runs.")
log("=" * 56)

report = reports / "01-WireGuard-Performance-Analysis.txt"
report.write_text("\n".join(output) + "\n")

print(f"\nReport saved: {report.name}")
