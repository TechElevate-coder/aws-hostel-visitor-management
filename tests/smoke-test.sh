#!/usr/bin/env bash
# Three post-deployment checks:
#   1. Application accessibility   (through the ALB)
#   2. Load balancing              (requests reach more than one instance)
#   3. CloudFront delivery         (static assets served via the CDN)
#
# Usage: ./tests/smoke-test.sh <alb-dns-name> <cloudfront-domain>
set -uo pipefail

ALB="${1:?usage: smoke-test.sh <alb-dns> <cloudfront-domain>}"
CDN="${2:?usage: smoke-test.sh <alb-dns> <cloudfront-domain>}"
pass=0; fail=0
check() { if [ "$2" = "true" ]; then echo "PASS  $1"; pass=$((pass+1)); else echo "FAIL  $1"; fail=$((fail+1)); fi; }

# 1. Accessibility
code=$(curl -s -o /dev/null -w '%{http_code}' "http://${ALB}/health")
check "Application reachable via ALB (/health returned ${code})" "$([ "$code" = 200 ] && echo true || echo false)"

# 2. Load balancing: the page footer shows the serving instance id
ids=$(for _ in $(seq 1 20); do curl -s "http://${ALB}/" | grep -o 'i-[0-9a-f]\{8,17\}'; done | sort -u | wc -l)
check "Load balancing across instances (${ids} distinct instance IDs seen)" "$([ "$ids" -ge 2 ] && echo true || echo false)"

# 3. CloudFront
headers=$(curl -sI "https://${CDN}/static/style.css")
echo "$headers" | head -1
via=$(echo "$headers" | grep -ci 'x-cache\|x-amz-cf-id')
check "Static asset served through CloudFront" "$([ "$via" -ge 1 ] && echo true || echo false)"

echo; echo "Passed: ${pass}  Failed: ${fail}"
[ "$fail" -eq 0 ]
