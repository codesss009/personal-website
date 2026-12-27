---
title: Role Chaining in AWS IAM
date: 2025-05-03
tags: [AWS, IAM, Security, Least Privilege]
description: Letting a minimal service role assume a time-boxed target role via sts:AssumeRole to preserve least privilege and simplify auditing.
---

## Introduction

The basic premise of **Role Chaining** is to let an IAM role assume another IAM role, without directly assuming the role.

---

## Why Use Role Chaining?

Security is the main concern, but let's dive deeper into what constitutes this:

1. **Principle of Least Privilege** — Keep the service role to minimal access, as the developer role has elevated privileges.
2. **Time-boxed Access** — The service role assuming a chained role with a short session duration limits resource exhaustion (unintended long-running jobs) and scopes automation jobs to a limited window.
3. **Maintain a Single Central Role with Elevated Privileges** — Avoiding cloning permissions to other roles and maintaining a single role with elevated privileges eases auditing, logging activity, and prevents permission sprawl.

---

## Architecture

<figure class="arch-diagram">
  <div class="arch-diagram-scroll">
    <svg class="arch-svg" viewBox="0 0 640 120" role="img" aria-label="Architecture diagram showing an EC2 service role assuming a developer target role via sts:AssumeRole to access AWS resources.">
      <rect class="diag-box" x="12" y="24" width="158" height="72" rx="8"/>
      <text class="diag-title" x="91" y="51" text-anchor="middle">EC2 Service Role</text>
      <text class="diag-sub" x="91" y="69" text-anchor="middle">Initial Role</text>
      <text class="diag-sub" x="91" y="83" text-anchor="middle">minimal access</text>

      <path class="diag-line-accent" d="M 170 60 L 303 60"/>
      <polygon class="diag-arrow-accent" points="309,60 301,56 301,64"/>
      <text class="diag-accent-text" x="239" y="48" text-anchor="middle">sts:AssumeRole</text>
      <text class="diag-sub" x="239" y="76" text-anchor="middle">time-boxed session</text>

      <rect class="diag-box-accent" x="310" y="24" width="158" height="72" rx="8"/>
      <text class="diag-title" x="389" y="51" text-anchor="middle">Developer Role</text>
      <text class="diag-sub" x="389" y="69" text-anchor="middle">Target Role</text>
      <text class="diag-sub" x="389" y="83" text-anchor="middle">elevated access</text>

      <path class="diag-line" d="M 468 60 L 503 60"/>
      <polygon class="diag-arrow" points="509,60 501,56 501,64"/>

      <rect class="diag-box-soft" x="510" y="24" width="118" height="72" rx="8"/>
      <text class="diag-title" x="569" y="56" text-anchor="middle">AWS Resources</text>
      <text class="diag-sub" x="569" y="74" text-anchor="middle">S3, etc.</text>
    </svg>
  </div>
  <figcaption>Role chaining flow from initial EC2 service role to target developer role.</figcaption>
</figure>

---

## Implementing Role Chaining

### Step 1 — Update Trust Relationship of the Target Role

Assuming the developer role and a service role are already in place, first change the trust relationship of the **developer role** (target role).

Add the ARN of your service role (initial role) to the principal in the target role's trust policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::<ACCOUNT_ID>:role/ROLE-NAME"
      },
      "Action": "sts:AssumeRole",
      "Condition": {
        "StringLike": {
          "aws:userid": [
            "*:yyyy@yyy.com",
            "*:xxxx@xxx.com"
          ]
        }
      }
    },
    {
      "Sid": "Statement1",
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::<ACCOUNT_ID>:role/<service-role-name>"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

> **Quick Tip:** Add a new statement block to the trust policy rather than modifying existing ones. This avoids inheriting conditions that could inadvertently block role chaining.

---

### Step 2 — Update Permission Policy of the Initial Role

Update the permission policy of the **service role** (initial role) to allow it to assume the developer role (target role):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "sts:AssumeRole",
      "Resource": "arn:aws:iam::<ACCOUNT_ID>:role/<developer-role-name>"
    }
  ]
}
```

---

### Step 3 — Assume the Target Role with the Boto3 SDK

Use the Boto3 SDK in Python to assume the target role wherever elevated access is required:

```python
import boto3

# Step 1: Assume DeveloperRole
sts = boto3.client("sts")
response = sts.assume_role(
    RoleArn="arn:aws:iam::<ACCOUNT_ID>:role/DeveloperRole",
    RoleSessionName="DevRoleSession",
)

# Step 2: Use the credentials to access S3
creds = response["Credentials"]
s3 = boto3.client(
    "s3",
    aws_access_key_id=creds["AccessKeyId"],
    aws_secret_access_key=creds["SecretAccessKey"],
    aws_session_token=creds["SessionToken"],
)

# Step 3: Validate the role that is being assumed
assumed = boto3.Session(
    aws_access_key_id=creds["AccessKeyId"],
    aws_secret_access_key=creds["SecretAccessKey"],
    aws_session_token=creds["SessionToken"],
)
print(assumed.client("sts").get_caller_identity())

# Step 4: Validate access to services and resources via Role Chaining
print(s3.list_buckets())
```

---

## References

- [AWS STS AssumeRole Documentation](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html)
- [IAM Roles Best Practices — AWS Whitepaper](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [Delegating Access Across AWS Accounts](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_common-scenarios_aws-accounts.html)
