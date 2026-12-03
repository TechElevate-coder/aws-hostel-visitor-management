# AWS Cloud-Based Hostel Visitor Management System

[![ci](https://github.com/TechElevate-coder/aws-hostel-visitor-management/actions/workflows/ci.yml/badge.svg)](https://github.com/TechElevate-coder/aws-hostel-visitor-management/actions/workflows/ci.yml)

A web application for recording hostel visitors (sign-in, sign-out, who they are visiting), deployed on AWS behind a load balancer with auto scaling and a CDN for static assets.

**Stack:** Python (Flask, Gunicorn) · Nginx · Amazon Linux 2023 · EC2 · Application Load Balancer · Auto Scaling · S3 · CloudFront · IAM · Systems Manager Parameter Store

## Architecture

```mermaid
flowchart LR
    user([Users]) --> cf[CloudFront]
    user --> alb[Application Load Balancer]
    cf --> s3[(S3 - static assets, private via OAC)]
    alb --> a1[EC2 + Nginx + Gunicorn - AZ a]
    alb --> a2[EC2 + Nginx + Gunicorn - AZ b]
    asg[Auto Scaling group + Launch Template] -.-> a1
    asg -.-> a2
    a1 -.->|IAM role| ssm[Parameter Store]
    a2 -.->|IAM role| ssm
```

## What this project demonstrates

| Area | Implementation |
|------|----------------|
| Linux and web server setup | Nginx reverse proxy to Gunicorn managed by systemd ([deploy/](deploy)) |
| Secure configuration | App secrets in Parameter Store (SecureString), read at boot through an IAM instance role limited to `/hostel/prod/*` ([iam/](iam)) |
| Scalability | Launch template and Auto Scaling group across two AZs, ELB health checks on `/health` |
| Traffic distribution | Application Load Balancer with a target group |
| Content delivery | Static assets in a private S3 bucket served through CloudFront (OAC) |
| Validation | Smoke test covering accessibility, load balancing and CloudFront delivery ([tests/smoke-test.sh](tests/smoke-test.sh)) |

## Run locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r app/requirements.txt pytest
DATABASE_PATH=./visitors.db python app/app.py     # http://127.0.0.1:5000
pytest -q tests
```

## Deploy to AWS

Follow the step-by-step [deployment guide](docs/deployment-guide.md). It covers Parameter Store, the IAM role, S3 and CloudFront, the launch template, the ALB and the Auto Scaling group.

## Verify the deployment

```bash
./tests/smoke-test.sh <alb-dns-name> <cloudfront-domain>
```


## Deployment evidence

This project was deployed on AWS and tested. The [docs/evidence](docs/evidence) folder contains:

- Smoke test output: 3 of 3 checks passed (ALB reachable, load balancing across 2 instances, CloudFront delivery)
- Target group health and instances running in two Availability Zones
- Console screenshots of the application, Auto Scaling group, CloudFront, load balancer and IAM role

## Known limitations and next steps

- Visitor records are stored in SQLite on each instance, so data is not shared between instances. A production version should move to Amazon RDS (see my [three-tier Terraform project](https://github.com/TechElevate-coder/aws-three-tier-terraform) for a Multi-AZ RDS setup).
- Add HTTPS on the ALB with an ACM certificate.
- Add authentication for hostel staff.
- Define this stack in Terraform.

## License

MIT
