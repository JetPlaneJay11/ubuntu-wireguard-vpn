# WireGuard split tunnel on Ubuntu

I built a two-VM network in VirtualBox to answer a practical question. Can I reach a server over a private IPv4 and IPv6 tunnel while keeping SSH reachable on the management network and ordinary internet traffic on the original gateway?

## What routed where

| Desktop destination | Interface | What I checked |
|---|---|---|
| Server tunnel addresses | wg0 | IPv4 and IPv6 echo replies in both directions |
| Server management address | enp0s8 | SSH reconnected after server restart |
| Public IPv4 and IPv6 test addresses | enp0s3 | Route lookups and default gateways |

I limited client AllowedIPs to one IPv4 host and one IPv6 host. The outer WireGuard transport used IPv4 UDP port 51820. I kept the management path available during changes. The server used nftables with default drop policies on input, forward and output.

## Three checks that mattered

1. **Packet size.** Both IPv4 and IPv6 returned four of four pings at 1,500 bytes directly and 1,420 bytes through the tunnel. These checks establish that the sizes worked in this lab. They do not establish the maximum possible MTU.
2. **Payload visibility.** I sent six marked IPv4 pings. The direct capture exposed the marker in all 12 echo packets. A simultaneous capture during the VPN run showed it in 12 packets on wg0 and zero of 12 outer WireGuard packets. The outer addresses and UDP port remained visible.
3. **Restart and cleanup.** After recovery troubleshooting, the server booted normally with no failed units. I verified both peers after restart. The client retained a 25-second keepalive and the expected split routes. The final checks confirmed benchmark cleanup.

## Performance in this lab

| Path | Mean RTT, 50 pings | TCP receiver, 30 s |
|---|---:|---:|
| Direct IPv4 | 0.677 ms | 1,630 Mbps |
| Tunnel IPv4 | 1.523 ms | 133 Mbps |
| Direct IPv6 | 0.702 ms | 781 Mbps |
| Tunnel IPv6 | 1.748 ms | 138 Mbps |

I used Python to compare the eight saved results. Each VM had two virtual CPUs. A monitored single-stream IPv4 run reached 138 Mbps at 94.02% desktop CPU use. Four streams reached 140 Mbps at 96.49%. CPU pressure is a plausible constraint. The tests do not isolate encryption cost, and the direct IPv4 run also recorded 5,875 TCP retransmissions. These are individual runs on one host.

## Reproduce the comparison

From this folder, run `python3 scripts/benchmark-analysis.py` with Python 3. It rewrites the report in `reports/` using eight summary excerpts in `results/`. These retain the ping totals, round-trip summaries and iperf3 sender and receiver lines. The regenerated report matches the saved analysis apart from the timestamp.

| Monitored IPv4 run | Receiver | Desktop non-idle | Server non-idle |
|---|---:|---:|---:|
| One stream | 138 Mbps | 94.02% | 74.19% |
| Four streams | 140 Mbps | 96.49% | 75.93% |

These separate tests measured only a 2 Mbps difference. CPU figures are 100 minus the average idle percentage across both virtual CPUs. I would keep the tested MTU and repeat the comparisons under controlled host load before changing settings.

## Final validation

The last server boot used a one-time `nomodeset` option. The earlier boot freeze remains unexplained. I left the saved GRUB settings unchanged. These results were recorded manually after the restart.

| Check | Observed result |
|---|---|
| WireGuard configuration on each VM | Active service, root ownership and mode 600 |
| Server | One configured peer, UDP 51820, zero failed units |
| nftables | Input, forward and output default to drop |
| Benchmark cleanup | No listener on 5201 and no literal 5201 in the displayed ruleset |
| Client IPv4 | 4/4 replies, mean 1.452 ms |
| Client IPv6 | 4/4 replies, mean 1.491 ms |
| Route lookups | VPN peer via wg0 and public IPv4 destination via enp0s3 |
| SSH | Remote hostname returned ubuntu-server |

The short tests confirm reachability at that moment. They are separate from the 50-ping benchmarks.

## Recheck the lab

Run `bash validate.sh desktop` on the desktop and `bash validate.sh server` on the server. The script expects the original lab addresses and interface names. It checks live state without changing configuration and uses sudo for WireGuard and nftables queries. It prints no keys. Review any failure individually. The server check assumes benchmarking has stopped.

The included script is a new follow-up check. The historical results above come from the archived test files, packet captures and lab screenshots. Unauthorized-peer rejection has not been tested here. Raw captures, private configurations and machine snapshots are excluded.

[Read the case study](WireGuard-Lab.pdf)
