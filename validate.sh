#!/usr/bin/env bash
# Read-only checks for this lab. No configuration files or peer keys printed.
set -uo pipefail
export LC_ALL=C
role=${1:-}
case "$role:$(hostname -s)" in
  desktop:ubuntu-desktop) peer4=10.77.0.1; peer6=fd77:6::1 ;;
  server:ubuntu-server) peer4=10.77.0.2; peer6=fd77:6::2 ;;
  *) echo "Use bash validate.sh desktop on ubuntu-desktop or bash validate.sh server on ubuntu-server"; exit 2 ;;
esac
sudo -v || exit 2
failed=0
check() {
  local label=$1
  shift
  if "$@"; then echo "PASS  $label"; else echo "FAIL  $label"; failed=$((failed+1)); fi
}
route() { ip "$1" route get "$2" | grep -E " dev $3( |$)" >/dev/null; }
echo "$role  $(date -u +%FT%TZ)"
check 'WireGuard active' systemctl is-active --quiet wg-quick@wg0
check 'WireGuard enabled' systemctl is-enabled --quiet wg-quick@wg0
check 'IPv4 peer route' route -4 "$peer4" wg0
check 'IPv6 peer route' route -6 "$peer6" wg0
check 'Config root-owned and mode 600' test "$(sudo stat -c '%a:%u:%g' /etc/wireguard/wg0.conf)" = 600:0:0
check 'Single configured peer' test "$(sudo wg show wg0 peers | wc -l)" -eq 1
for family in 4 6; do
  peer=$peer4
  if [[ $family == 6 ]]; then peer=$peer6; fi
  check "IPv$family tunnel replies" ping "-$family" -I wg0 -q -c 4 -W 2 -w 10 "$peer"
done
if [[ $role == desktop ]]; then
  check 'SSH route' route -4 10.10.10.20 enp0s8
  check 'IPv4 internet route' route -4 8.8.8.8 enp0s3
  check 'IPv6 internet route' route -6 2001:4860:4860::8888 enp0s3
  keepalive() { sudo wg show wg0 persistent-keepalive | awk '$2==25 {n++} END {exit !(NR==1 && n==1)}'; }
  check 'Client keepalive 25 s' keepalive
else
  check 'Firewall active' systemctl is-active --quiet nftables
  check 'Firewall enabled' systemctl is-enabled --quiet nftables
  check 'WireGuard UDP port' test "$(sudo wg show wg0 listen-port)" = 51820
  rules=$(sudo nft list ruleset) || exit 2
  for hook in input forward output; do
    check "$hook default drop" grep -Eq "hook $hook .*policy drop" <<<"$rules"
  done
  clean() { ! grep -Eq 'bench(wg)?[46]|benchcpu|benchparallel|\b5201\b' <<<"$rules"; }
  check 'No benchmark entries in ruleset' clean
  listeners=$(ss -H -ltn 'sport = :5201') || exit 2
  check 'No TCP 5201 listener' test -z "$listeners"
fi
echo "Failed checks = $failed"
exit "$((failed > 0))"
