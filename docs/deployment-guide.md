# Deployment guide

Replace `eu-west-1` and the placeholder names with your own. Every command below uses the AWS CLI; the same steps can be done in the console.

## 0. Prerequisites

- AWS account, AWS CLI configured
- A VPC with at least two public subnets in different AZs (the default VPC works for this project)

## 1. Store configuration in Parameter Store

```bash
aws ssm put-parameter --name /hostel/prod/secret_key \
  --type SecureString --value "$(python3 -c 'import secrets; print(secrets.token_hex(32))')"

# Set after step 3 (CloudFront domain), e.g. https://d1234abcd.cloudfront.net
aws ssm put-parameter --name /hostel/prod/static_base_url \
  --type String --value "https://REPLACE_WITH_CLOUDFRONT_DOMAIN" --overwrite
```

## 2. Create the IAM role for the instances

```bash
aws iam create-role --role-name hostel-ec2-role \
  --assume-role-policy-document file://iam/ec2-trust-policy.json

aws iam put-role-policy --role-name hostel-ec2-role --policy-name hostel-read-params \
  --policy-document file://iam/ec2-permissions-policy.json

# Session Manager access (no SSH keys or port 22 needed)
aws iam attach-role-policy --role-name hostel-ec2-role \
  --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore

aws iam create-instance-profile --instance-profile-name hostel-ec2-profile
aws iam add-role-to-instance-profile --instance-profile-name hostel-ec2-profile --role-name hostel-ec2-role
```

The role can read only parameters under `/hostel/prod/`. That is the least-privilege access the project relies on.

## 3. S3 bucket and CloudFront for static assets

```bash
BUCKET=hostel-static-$(aws sts get-caller-identity --query Account --output text)
aws s3 mb s3://$BUCKET --region eu-west-1
aws s3api put-public-access-block --bucket $BUCKET \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

aws s3 sync app/static s3://$BUCKET/static
```

Create the CloudFront distribution in the console (simplest):

1. CloudFront, Create distribution, origin = the S3 bucket.
2. Origin access: **Origin access control (OAC)**, then copy the generated bucket policy into the bucket.
3. Viewer protocol policy: Redirect HTTP to HTTPS.
4. Note the distribution domain (`dxxxx.cloudfront.net`) and update the `static_base_url` parameter from step 1.

The bucket stays private. Only CloudFront can read it.

## 4. Launch template

- AMI: Amazon Linux 2023
- Instance type: `t3.micro`
- IAM instance profile: `hostel-ec2-profile`
- Security group: inbound HTTP 80 **from the ALB security group only** (created in step 5)
- Advanced: Metadata version = V2 only
- User data: contents of [`deploy/user-data.sh`](../deploy/user-data.sh), with `REPO_URL` and `REGION` edited

## 5. Application Load Balancer

1. Create a security group for the ALB: inbound HTTP 80 from `0.0.0.0/0`.
2. Create a target group: protocol HTTP, port 80, health check path `/health`.
3. Create an internet-facing ALB across two public subnets, with an HTTP:80 listener forwarding to the target group.

## 6. Auto Scaling group

- Launch template from step 4
- Subnets in at least two AZs
- Attach the target group from step 5, health check type **ELB**
- Min 2, desired 2, max 4
- Scaling policy: target tracking, average CPU 50%

## 7. Verify

```bash
./tests/smoke-test.sh <alb-dns-name> <cloudfront-domain>
```

This runs three checks: application accessibility, load balancing across instances and CloudFront delivery. Save the output and screenshots to `docs/evidence/`.

## 8. Clean up

Delete in this order: Auto Scaling group, ALB, target group, launch template, CloudFront distribution (disable first), S3 bucket (empty first), IAM role and instance profile, Parameter Store parameters.
