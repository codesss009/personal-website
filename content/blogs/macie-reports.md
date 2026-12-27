---
title: Delivering AWS Macie Findings — A Secure and Scalable Way
date: 2025-05-31
tags: [AWS, Macie, S3, Security, IAM]
description: Granting team-specific read-only access to Amazon Macie findings by routing per-team discovery job exports directly to dedicated S3 buckets.
---

## Introduction

Amazon Macie is a powerful security service that uses machine learning to automatically discover, classify, and protect sensitive data stored in Amazon S3. For security teams, it offers a centralized way to manage data security posture, detect risks, and ensure compliance across large S3 estates.

But what happens when multiple teams manage their own buckets? How do you allow those teams to view **only their own** Macie findings — without exposing sensitive data from other parts of the organization?

This post walks through a practical, secure, and scalable approach for granting team-specific read-only access to Macie findings by directly mapping findings to S3 buckets using a centralized Macie setup.

---

## The Challenge

AWS Macie is enabled at the account level, and its findings reference S3 buckets and objects where sensitive data is discovered.

However:

- Macie findings are **not taggable**
- IAM does **not** support `macie2:resourceBucketName` as a condition key
- There is **no direct way** to restrict access to findings based on S3 bucket ownership in IAM

This makes team-level access control seem tricky at first glance.

From an IAM policy perspective, there are effectively only two options out of the box — **full access** to Macie findings or **no access**. What we actually want is to map access to Macie findings of an S3 bucket to the team that owns that bucket.

---

## Design Overview

### The Simplest Working Architecture

1. Central platform / security team creates and runs Macie jobs
2. Macie writes findings to each team's dedicated S3 bucket
3. Teams read their own results directly from S3

<figure class="arch-diagram">
  <div class="arch-diagram-scroll">
    <svg class="arch-svg" viewBox="0 0 660 206" role="img" aria-label="Architecture diagram showing a central AWS Macie admin account running per-team discovery jobs that export findings to dedicated S3 report buckets.">
      <rect class="diag-box-accent" x="12" y="68" width="154" height="70" rx="8"/>
      <text class="diag-title" x="89" y="97" text-anchor="middle">Admin Account</text>
      <text class="diag-accent-text" x="89" y="117" text-anchor="middle">Macie Enabled</text>

      <path class="diag-line-accent" d="M 166 103 L 196 103"/>
      <path class="diag-line-accent" d="M 196 36 L 196 170"/>
      <path class="diag-line-accent" d="M 196 36 L 222 36"/>
      <path class="diag-line-accent" d="M 196 103 L 222 103"/>
      <path class="diag-line-accent" d="M 196 170 L 222 170"/>
      <polygon class="diag-arrow-accent" points="227,36 219,32 219,40"/>
      <polygon class="diag-arrow-accent" points="227,103 219,99 219,107"/>
      <polygon class="diag-arrow-accent" points="227,170 219,166 219,174"/>

      <rect class="diag-box" x="228" y="14" width="174" height="44" rx="6"/>
      <text class="diag-label" x="315" y="34" text-anchor="middle">team-dev-macie-scan</text>
      <text class="diag-sub" x="315" y="49" text-anchor="middle">discovery job</text>

      <rect class="diag-box" x="228" y="81" width="174" height="44" rx="6"/>
      <text class="diag-label" x="315" y="101" text-anchor="middle">team-qa-macie-scan</text>
      <text class="diag-sub" x="315" y="116" text-anchor="middle">discovery job</text>

      <rect class="diag-box" x="228" y="148" width="174" height="44" rx="6"/>
      <text class="diag-label" x="315" y="168" text-anchor="middle">team-x-macie-scan</text>
      <text class="diag-sub" x="315" y="183" text-anchor="middle">discovery job</text>

      <path class="diag-line" d="M 402 36 L 430 36"/>
      <path class="diag-line" d="M 402 103 L 430 103"/>
      <path class="diag-line" d="M 402 170 L 430 170"/>
      <polygon class="diag-arrow" points="435,36 427,32 427,40"/>
      <polygon class="diag-arrow" points="435,103 427,99 427,107"/>
      <polygon class="diag-arrow" points="435,170 427,166 427,174"/>

      <rect class="diag-box-soft" x="436" y="14" width="212" height="44" rx="6"/>
      <text class="diag-label" x="542" y="34" text-anchor="middle">s3://team-dev-macie-reports</text>
      <text class="diag-sub" x="542" y="49" text-anchor="middle">read-only · team dev</text>

      <rect class="diag-box-soft" x="436" y="81" width="212" height="44" rx="6"/>
      <text class="diag-label" x="542" y="101" text-anchor="middle">s3://team-qa-macie-reports</text>
      <text class="diag-sub" x="542" y="116" text-anchor="middle">read-only · team qa</text>

      <rect class="diag-box-soft" x="436" y="148" width="212" height="44" rx="6"/>
      <text class="diag-label" x="542" y="168" text-anchor="middle">s3://team-x-macie-reports</text>
      <text class="diag-sub" x="542" y="183" text-anchor="middle">read-only · team x</text>
    </svg>
  </div>
  <figcaption>Centralized Macie admin account routing per-team discovery exports directly to isolated S3 buckets.</figcaption>
</figure>

---

## Step-by-Step Guide

### Step 1 — Organize Buckets by Team

Identify which buckets belong to each team. Optionally, tag each bucket with an owner identifier:

```bash
aws s3api put-bucket-tagging --bucket team-dev-data-bucket \
  --tagging 'TagSet=[{Key=owner,Value=team-dev}]'
```

> **Note:** Tagging is optional for Macie itself, but is good practice for cost monitoring, long-term governance, and enabling ABAC (Attribute-Based Access Control) in the future.

---

### Step 2 — Create Macie Discovery Jobs per Team

In the admin account where Macie is enabled:

- Create **one Macie job per team**
- Target only that team's S3 buckets
- Schedule the job as needed (one-time, daily, etc.)

For example:

| Job Name | Scans |
|---|---|
| `team-dev-macie-scan` | `team-dev-data-bucket` |
| `team-qa-macie-scan` | `team-qa-data-bucket` |

> **This is the key move:** findings will only exist for the team's data, so no complex IAM filtering is required.

---

### Step 3 — Grant Macie Permission to Write to Team Buckets

Add the following bucket policy to each team's S3 results bucket:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowMacieToWriteFindings",
      "Effect": "Allow",
      "Principal": {
        "Service": "macie.amazonaws.com"
      },
      "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::team-dev-macie-reports/*",
      "Condition": {
        "StringEquals": {
          "aws:SourceAccount": "123456789012"
        },
        "ArnLike": {
          "aws:SourceArn": "arn:aws:macie2:*:123456789012:*"
        }
      }
    }
  ]
}
```

> Replace `123456789012` with your AWS Account ID and update the bucket name accordingly.

---

### Step 4 — Configure Macie Jobs to Export to Team Buckets

From the Macie console in the admin account:

1. Create a classification job for each team
2. Under **"Additional settings"**, check **"Export classification results"**
3. Enter the appropriate S3 bucket as the destination:

```
s3://team-dev-macie-reports
```

Macie will now automatically export classification findings into that bucket.

---

### Step 5 — Points for Teams to Note

- Teams can only see findings tied to **their own buckets**
- If no findings appear, it is likely because their buckets were not included in the Macie job

---

## Why This Design Works

| Property | Detail |
|---|---|
| **Simple** | No unsupported tag conditions, no Macie console access required |
| **Secure** | Follows Least Privilege; bucket-level access control enforced |
| **Admin Control** | Centralized job management, cost visibility, and compliance |
| **Scalable** | New team? Create another job and map to their S3 bucket — no refactoring needed |
