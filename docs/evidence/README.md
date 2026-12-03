# Deployment evidence

Captured from a real deployment in AWS eu-west-1.

| File | Shows |
|------|-------|
| smoke-test-output.txt | Smoke test: 3 checks passed (ALB reachable, load balancing across 2 instances, CloudFront delivery) |
| target-health.txt | Both targets healthy in the ALB target group |
| instances-two-azs.txt | Two running instances in eu-west-1a and eu-west-1b |
| scaling-policy.txt | CPU target-tracking scaling policy on the Auto Scaling group |
| 01, 02 PNG | The running application in the browser, showing the serving instance ID |
| 03, 04 PNG | Target group with healthy targets |
| 05 PNG | Auto Scaling group instances |
| 06, 07 PNG | CloudFront distribution |
| 08, 09 PNG | Application Load Balancer across two Availability Zones |
| 10 PNG | IAM role with least-privilege permissions |
