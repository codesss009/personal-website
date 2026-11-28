---
title: Amazon Bedrock Inference Profiles
date: 2026-05-08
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
