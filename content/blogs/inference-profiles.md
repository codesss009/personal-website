---
title: Amazon Bedrock Inference Profiles
date: 2025-05-24
tags: [AWS, Bedrock, GenAI]
description: How system-defined and application inference profiles help isolate usage, control parameters, and track GenAI costs on Amazon Bedrock.
---

Amazon Bedrock is a unified service providing a platform to access various Gen-AI foundational models provided by vendors like Meta, Anthropic, Amazon, and others.

## Inference Profile

An inference profile lets you wrap model invocation to route requests and track usage for cost monitoring. It also lets you access cross-region models and define custom profile parameters such as `top_k` and `temperature` to tune foundational model behavior.

There are two types of inference profiles offered by AWS:

- System-defined inference profile
- Application inference profile

### System-Defined Inference Profile

A system-defined inference profile is a pre-existing profile offered by Amazon that gives you cross-region access across supported AWS regions.

Advanced models like Claude 3.7 Sonnet support system-defined inference profiles for cross-region routing, while custom application inference profiles depend on per-model AWS support.

### Application Inference Profile

Application inference profiles let you create your own inference environment with custom settings and permissions.

This lets you fine-tune model behavior by setting up parameters, restrict usage through IAM, and track costs at the application level. When you have multiple applications and want to track and restrict access separately, application inference profiles help isolate them cleanly.

## Architecture

<figure class="arch-diagram">
  <div class="arch-diagram-scroll">
    <svg class="arch-svg" viewBox="0 0 680 262" role="img" aria-label="Architecture diagram showing an Amazon Bedrock Inference Profile linked to a Base Model ID and AWS Regions, with two types: System-defined Profile and Application Profile, where an Application Profile copies from a System-defined Profile and accepts Tags for IAM and cost tracking.">
      <!-- Top Row: Inference Profile -> Base Model ID -> AWS Regions -->
      <rect class="diag-box-accent" x="135" y="18" width="156" height="54" rx="8"/>
      <text class="diag-title" x="213" y="49" text-anchor="middle">Inference Profile</text>

      <path class="diag-line" d="M 291 45 L 352 45"/>
      <polygon class="diag-arrow" points="357,45 349,41 349,49"/>
      <text class="diag-sub" x="324" y="36" text-anchor="middle">related to</text>

      <rect class="diag-box" x="358" y="18" width="128" height="54" rx="8"/>
      <text class="diag-title" x="422" y="49" text-anchor="middle">Base Model ID</text>

      <path class="diag-line" d="M 486 45 L 540 45"/>
      <polygon class="diag-arrow" points="545,45 537,41 537,49"/>
      <text class="diag-sub" x="515" y="36" text-anchor="middle">related to</text>

      <rect class="diag-box-soft" x="554" y="10" width="110" height="54" rx="8"/>
      <rect class="diag-box" x="546" y="18" width="110" height="54" rx="8"/>
      <text class="diag-title" x="601" y="49" text-anchor="middle">AWS Region</text>

      <!-- Inheritance Bracket: Types -->
      <polygon class="diag-arrow-accent" points="213,74 205,87 221,87"/>
      <path class="diag-line-accent" d="M 213 87 L 213 116"/>
      <path class="diag-line-accent" d="M 92 116 L 334 116"/>
      <path class="diag-line-accent" d="M 92 116 L 92 152"/>
      <path class="diag-line-accent" d="M 334 116 L 334 152"/>
      <rect x="188" y="107" width="50" height="17" rx="4" style="fill: var(--surface);"/>
      <text class="diag-accent-text" x="213" y="119" text-anchor="middle">types</text>

      <!-- Bottom Row: System-defined -> Application <- Tags -->
      <rect class="diag-box" x="14" y="152" width="156" height="64" rx="8"/>
      <text class="diag-title" x="92" y="179" text-anchor="middle">System-defined</text>
      <text class="diag-sub" x="92" y="198" text-anchor="middle">Inference Profile</text>
      <text class="diag-sub" x="92" y="233" text-anchor="middle">inference-profile</text>
      <text class="diag-sub" x="92" y="247" text-anchor="middle">SYSTEM_DEFINED</text>

      <path class="diag-line" stroke-dasharray="4 3" d="M 170 184 L 243 184"/>
      <polygon class="diag-arrow" points="249,184 241,180 241,188"/>
      <text class="diag-sub" x="209" y="175" text-anchor="middle">copy from</text>

      <rect class="diag-box-accent" x="250" y="152" width="168" height="64" rx="8"/>
      <text class="diag-title" x="334" y="179" text-anchor="middle">Application</text>
      <text class="diag-sub" x="334" y="198" text-anchor="middle">Inference Profile</text>
      <text class="diag-sub" x="334" y="233" text-anchor="middle">application-inference-profile</text>
      <text class="diag-accent-text" x="334" y="247" text-anchor="middle">APPLICATION</text>

      <path class="diag-line-accent" d="M 498 184 L 425 184"/>
      <polygon class="diag-arrow-accent" points="419,184 427,180 427,188"/>
      <text class="diag-sub" x="460" y="175" text-anchor="middle">cost / IAM</text>

      <rect class="diag-box-soft" x="510" y="140" width="152" height="64" rx="8"/>
      <rect class="diag-box-soft" x="504" y="146" width="152" height="64" rx="8"/>
      <rect class="diag-box" x="498" y="152" width="152" height="64" rx="8"/>
      <text class="diag-title" x="574" y="188" text-anchor="middle">Tags</text>
    </svg>
  </div>
  <figcaption>How system-defined and application inference profiles map to base models, AWS Regions, and cost/IAM tags.</figcaption>
</figure>

## How to Invoke a Model Using an Inference Profile

Below is Python code using the Boto3 SDK to invoke a model using an inference profile:

```python
import json
import boto3

bedrock_runtime = boto3.client("bedrock-runtime", region_name="us-east-1")

response = bedrock_runtime.invoke_model(
    modelId="arn:aws:bedrock:us-east-1:<account-id>:application-inference-profile/claude-customer-support",
    body=json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 512,
        "messages": [
            {"role": "user", "content": "How do I reset my password?"}
        ],
    }),
    contentType="application/json",
)
```
