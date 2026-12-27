---
title: Building a Distributed ML Environment on AWS Using Ray and EC2 Auto Scaling Groups
date: 2025-10-07
tags: [AWS, Ray, CloudFormation, Auto Scaling, ML]
description: One-click CloudFormation for multi-instance-type EC2 Auto Scaling Groups that install Ray and auto-join a head node for distributed ML.
---

## Overview

Training large models, running hyperparameter sweeps, or serving concurrent inference jobs can quickly overwhelm a single EC2 instance. **Ray**, an open-source distributed computing framework, solves that by spreading workloads across many nodes while keeping your Python code almost unchanged.

This post walks through deploying a **multi-instance-type EC2 Auto Scaling Group cluster** with CloudFormation that automatically installs Ray, connects every worker to a Ray head node, and comes up ready for distributed ML out of the box.

---

## Architecture

<figure class="arch-diagram">
  <div class="arch-diagram-scroll">
    <svg class="arch-svg" viewBox="0 0 660 218" role="img" aria-label="Architecture diagram showing a CloudFormation stack deploying three EC2 Auto Scaling Groups for different instance types that install Ray via shared SSM UserData and auto-join a tagged Ray head node.">
      <rect class="diag-box" x="12" y="74" width="150" height="70" rx="8"/>
      <text class="diag-title" x="87" y="102" text-anchor="middle">CloudFormation</text>
      <text class="diag-sub" x="87" y="121" text-anchor="middle">/ray-cluster/userdata</text>

      <path class="diag-line" d="M 162 109 L 184 109"/>
      <path class="diag-line" d="M 184 40 L 184 178"/>
      <path class="diag-line" d="M 184 40 L 200 40"/>
      <path class="diag-line" d="M 184 109 L 200 109"/>
      <path class="diag-line" d="M 184 178 L 200 178"/>
      <polygon class="diag-arrow" points="205,40 197,36 197,44"/>
      <polygon class="diag-arrow" points="205,109 197,105 197,113"/>
      <polygon class="diag-arrow" points="205,178 197,174 197,182"/>

      <rect class="diag-box-soft" x="206" y="16" width="194" height="48" rx="6"/>
      <text class="diag-label" x="303" y="37" text-anchor="middle">ASG Group 1 · r5.4xlarge</text>
      <text class="diag-sub" x="303" y="53" text-anchor="middle">Role=ray-worker</text>

      <rect class="diag-box-soft" x="206" y="85" width="194" height="48" rx="6"/>
      <text class="diag-label" x="303" y="106" text-anchor="middle">ASG Group 2 · r5.2xlarge</text>
      <text class="diag-sub" x="303" y="122" text-anchor="middle">Role=ray-worker</text>

      <rect class="diag-box-soft" x="206" y="154" width="194" height="48" rx="6"/>
      <text class="diag-label" x="303" y="175" text-anchor="middle">ASG Group 3 · g4dn.4xlarge</text>
      <text class="diag-sub" x="303" y="191" text-anchor="middle">optional GPU · Role=ray-worker</text>

      <path class="diag-line-accent" d="M 400 40 L 424 40"/>
      <path class="diag-line-accent" d="M 400 109 L 424 109"/>
      <path class="diag-line-accent" d="M 400 178 L 424 178"/>
      <path class="diag-line-accent" d="M 424 40 L 424 178"/>
      <path class="diag-line-accent" d="M 424 109 L 450 109"/>
      <polygon class="diag-arrow-accent" points="455,109 447,105 447,113"/>

      <rect class="diag-box-accent" x="456" y="69" width="192" height="80" rx="8"/>
      <text class="diag-title" x="552" y="96" text-anchor="middle">Ray Head Node</text>
      <text class="diag-accent-text" x="552" y="115" text-anchor="middle">tag: Role=ray-head</text>
      <text class="diag-sub" x="552" y="133" text-anchor="middle">:6379 GCS · :8265 UI</text>
    </svg>
  </div>
  <figcaption>Multi-instance-type EC2 Auto Scaling Groups auto-joining a tagged Ray head node inside a private VPC.</figcaption>
</figure>

---

## CloudFormation Template

The template below deploys up to three EC2 Auto Scaling Groups with configurable instance types, counts, and EBS settings. A shared `UserData` script stored in SSM Parameter Store installs Ray on every worker and automatically discovers and joins the tagged head node—no manual worker wiring required.

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Description: >
  Launch up to 3 EC2 instance groups (types) with configurable counts
  and EBS settings for distributed Ray ML workers on AWS.

Parameters:
  ImageId:
    Type: AWS::EC2::Image::Id
    Description: AMI ID for worker nodes
  KeyName:
    Type: AWS::EC2::KeyPair::KeyName
    Description: EC2 KeyPair name
  SubnetIds:
    Type: List<AWS::EC2::Subnet::Id>
    Description: Private subnets for Auto Scaling Groups
  SecurityGroupIds:
    Type: List<AWS::EC2::SecurityGroup::Id>
    Description: Security groups to attach to instances
  VolumeType:
    Type: String
    AllowedValues: [gp3, gp2, io1, io2, st1, sc1, standard]
    Default: gp3
  VolumeSizeGiB:
    Type: Number
    Default: 200
    MinValue: 1
    Description: Root volume size (GiB)
  VolumeIops:
    Type: Number
    Default: 3000
    Description: IOPS for GP3/IOx (ignored for others)
  VolumeThroughput:
    Type: Number
    Default: 125
    Description: Throughput (MiB/s) for GP3 (ignored for others)
  Encrypted:
    Type: String
    AllowedValues: ['true', 'false']
    Default: 'false'
  DeleteOnTermination:
    Type: String
    AllowedValues: ['true', 'false']
    Default: 'true'
  SnapshotId:
    Type: String
    Default: ''
    Description: Optional snapshot ID for the root volume
  TagApplication:
    Type: String
    Default: ray-ml-cluster
  TagEnvironment:
    Type: String
    Default: dev
  NamePrefix:
    Type: String
    Default: ray-worker
  Group1InstanceType:
    Type: String
    Default: r5.4xlarge
  Group1DesiredCapacity:
    Type: Number
    Default: 2
    MinValue: 0
  Group2InstanceType:
    Type: String
    Default: r5.2xlarge
  Group2DesiredCapacity:
    Type: Number
    Default: 2
    MinValue: 0
  Group3InstanceType:
    Type: String
    Default: g4dn.4xlarge
  Group3DesiredCapacity:
    Type: Number
    Default: 0
    MinValue: 0

Conditions:
  HasSnapshot: !Not [!Equals [!Ref SnapshotId, ""]]
  Group1Enabled: !Not [!Equals [!Ref Group1DesiredCapacity, 0]]
  Group2Enabled: !Not [!Equals [!Ref Group2DesiredCapacity, 0]]
  Group3Enabled: !Not [!Equals [!Ref Group3DesiredCapacity, 0]]

Resources:
  # Shared UserData for installing Ray and connecting to head
  RayUserDataParam:
    Type: AWS::SSM::Parameter
    Properties:
      Name: /ray-cluster/userdata
      Type: String
      Value: |
        #!/bin/bash
        set -e
        apt-get update -y
        apt-get install -y python3-pip awscli
        pip install -U ray[default] boto3
        REGION=$(curl -s http://169.254.169.254/latest/meta-data/placement/region)
        HEAD_IP=$(aws ec2 describe-instances \
          --filters "Name=tag:Role,Values=ray-head" \
          --query "Reservations[*].Instances[*].PrivateIpAddress" \
          --output text --region ${REGION})
        echo "Connecting to Ray head at ${HEAD_IP}"
        ray start --address=${HEAD_IP}:6379 --block

  # Launch Template & ASG - Group 1
  LTGroup1:
    Type: AWS::EC2::LaunchTemplate
    Condition: Group1Enabled
    Properties:
      LaunchTemplateData:
        ImageId: !Ref ImageId
        InstanceType: !Ref Group1InstanceType
        KeyName: !Ref KeyName
        MetadataOptions:
          HttpEndpoint: enabled
          HttpTokens: required
          HttpPutResponseHopLimit: 2
        NetworkInterfaces:
          - DeviceIndex: 0
            AssociatePublicIpAddress: false
            Groups: !Ref SecurityGroupIds
        UserData: !Base64 !Ref RayUserDataParam
        BlockDeviceMappings:
          - DeviceName: /dev/xvda
            Ebs:
              Encrypted: !Ref Encrypted
              DeleteOnTermination: !Ref DeleteOnTermination
              VolumeSize: !Ref VolumeSizeGiB
              VolumeType: !Ref VolumeType
              Iops: !Ref VolumeIops
              Throughput: !Ref VolumeThroughput
              SnapshotId: !If [HasSnapshot, !Ref SnapshotId, !Ref "AWS::NoValue"]
        TagSpecifications:
          - ResourceType: instance
            Tags:
              - { Key: Role, Value: ray-worker }
              - { Key: application, Value: !Ref TagApplication }
              - { Key: environment, Value: !Ref TagEnvironment }
              - Key: Name
                Value: !Sub '${NamePrefix}-g1-${Group1InstanceType}'
          - ResourceType: volume
            Tags:
              - { Key: application, Value: !Ref TagApplication }
              - { Key: environment, Value: !Ref TagEnvironment }

  ASGGroup1:
    Condition: Group1Enabled
    Type: AWS::AutoScaling::AutoScalingGroup
    Properties:
      VPCZoneIdentifier: !Ref SubnetIds
      MinSize: !Ref Group1DesiredCapacity
      MaxSize: !Ref Group1DesiredCapacity
      DesiredCapacity: !Ref Group1DesiredCapacity
      LaunchTemplate:
        LaunchTemplateId: !Ref LTGroup1
        Version: !GetAtt LTGroup1.LatestVersionNumber
      Tags:
        - Key: Role
          Value: ray-worker
          PropagateAtLaunch: true
        - Key: Name
          Value: !Sub '${NamePrefix}-g1-${Group1InstanceType}'
          PropagateAtLaunch: true

  # Launch Template & ASG - Group 2
  LTGroup2:
    Type: AWS::EC2::LaunchTemplate
    Condition: Group2Enabled
    Properties:
      LaunchTemplateData:
        ImageId: !Ref ImageId
        InstanceType: !Ref Group2InstanceType
        KeyName: !Ref KeyName
        MetadataOptions:
          HttpEndpoint: enabled
          HttpTokens: required
          HttpPutResponseHopLimit: 2
        NetworkInterfaces:
          - DeviceIndex: 0
            AssociatePublicIpAddress: false
            Groups: !Ref SecurityGroupIds
        UserData: !Base64 !Ref RayUserDataParam
        BlockDeviceMappings:
          - DeviceName: /dev/xvda
            Ebs:
              Encrypted: !Ref Encrypted
              DeleteOnTermination: !Ref DeleteOnTermination
              VolumeSize: !Ref VolumeSizeGiB
              VolumeType: !Ref VolumeType
              Iops: !Ref VolumeIops
              Throughput: !Ref VolumeThroughput
              SnapshotId: !If [HasSnapshot, !Ref SnapshotId, !Ref "AWS::NoValue"]
        TagSpecifications:
          - ResourceType: instance
            Tags:
              - { Key: Role, Value: ray-worker }
              - { Key: application, Value: !Ref TagApplication }
              - { Key: environment, Value: !Ref TagEnvironment }
              - Key: Name
                Value: !Sub '${NamePrefix}-g2-${Group2InstanceType}'
          - ResourceType: volume
            Tags:
              - { Key: application, Value: !Ref TagApplication }
              - { Key: environment, Value: !Ref TagEnvironment }

  ASGGroup2:
    Condition: Group2Enabled
    Type: AWS::AutoScaling::AutoScalingGroup
    Properties:
      VPCZoneIdentifier: !Ref SubnetIds
      MinSize: !Ref Group2DesiredCapacity
      MaxSize: !Ref Group2DesiredCapacity
      DesiredCapacity: !Ref Group2DesiredCapacity
      LaunchTemplate:
        LaunchTemplateId: !Ref LTGroup2
        Version: !GetAtt LTGroup2.LatestVersionNumber
      Tags:
        - Key: Role
          Value: ray-worker
          PropagateAtLaunch: true
        - Key: Name
          Value: !Sub '${NamePrefix}-g2-${Group2InstanceType}'
          PropagateAtLaunch: true

  # Launch Template & ASG - Group 3
  LTGroup3:
    Type: AWS::EC2::LaunchTemplate
    Condition: Group3Enabled
    Properties:
      LaunchTemplateData:
        ImageId: !Ref ImageId
        InstanceType: !Ref Group3InstanceType
        KeyName: !Ref KeyName
        MetadataOptions:
          HttpEndpoint: enabled
          HttpTokens: required
          HttpPutResponseHopLimit: 2
        NetworkInterfaces:
          - DeviceIndex: 0
            AssociatePublicIpAddress: false
            Groups: !Ref SecurityGroupIds
        UserData: !Base64 !Ref RayUserDataParam
        BlockDeviceMappings:
          - DeviceName: /dev/xvda
            Ebs:
              Encrypted: !Ref Encrypted
              DeleteOnTermination: !Ref DeleteOnTermination
              VolumeSize: !Ref VolumeSizeGiB
              VolumeType: !Ref VolumeType
              Iops: !Ref VolumeIops
              Throughput: !Ref VolumeThroughput
              SnapshotId: !If [HasSnapshot, !Ref SnapshotId, !Ref "AWS::NoValue"]
        TagSpecifications:
          - ResourceType: instance
            Tags:
              - { Key: Role, Value: ray-worker }
              - { Key: application, Value: !Ref TagApplication }
              - { Key: environment, Value: !Ref TagEnvironment }
              - Key: Name
                Value: !Sub '${NamePrefix}-g3-${Group3InstanceType}'
          - ResourceType: volume
            Tags:
              - { Key: application, Value: !Ref TagApplication }
              - { Key: environment, Value: !Ref TagEnvironment }

  ASGGroup3:
    Condition: Group3Enabled
    Type: AWS::AutoScaling::AutoScalingGroup
    Properties:
      VPCZoneIdentifier: !Ref SubnetIds
      MinSize: !Ref Group3DesiredCapacity
      MaxSize: !Ref Group3DesiredCapacity
      DesiredCapacity: !Ref Group3DesiredCapacity
      LaunchTemplate:
        LaunchTemplateId: !Ref LTGroup3
        Version: !GetAtt LTGroup3.LatestVersionNumber
      Tags:
        - Key: Role
          Value: ray-worker
          PropagateAtLaunch: true
        - Key: Name
          Value: !Sub '${NamePrefix}-g3-${Group3InstanceType}'
          PropagateAtLaunch: true

Outputs:
  Group1AsgName:
    Condition: Group1Enabled
    Value: !Ref ASGGroup1
  Group2AsgName:
    Condition: Group2Enabled
    Value: !Ref ASGGroup2
  Group3AsgName:
    Condition: Group3Enabled
    Value: !Ref ASGGroup3
```

Deploy the stack:

```bash
aws cloudformation deploy \
  --template-file ray-multi-asg.yaml \
  --stack-name ray-ml-cluster
```

> **Note:** Configure IAM permissions for the Ray worker and head nodes based on the AWS resources your EC2 instances need to access. This post covers infrastructure deployment and cluster bootstrap; attach scoped IAM roles following least privilege.

---

## Launch the Ray Head Node

Spin up a small EC2 instance (for example, `t3.large`) in the same VPC and subnet, and tag it:

```bash
aws ec2 create-tags --resources <InstanceId> --tags Key=Role,Value=ray-head
```

Then start the Ray head process:

```bash
#!/bin/bash
sudo apt-get update -y
pip install -U ray[default]
ray start --head --port=6379 --dashboard-host=0.0.0.0
```

Once the head is running, the worker nodes launched by the stack automatically join the cluster.

---

## Verify the Cluster

On the head node:

```python
import ray

ray.init(address="auto")
print(ray.cluster_resources())
```

You should see CPU and GPU totals aggregated across all active ASG instance types. Open the Ray dashboard at:

```text
http://<head-node-private-ip>:8265
```

---

## Run a Distributed ML Task

```python
import time
import ray

ray.init(address="auto")

@ray.remote
def simulate(x):
    time.sleep(1)
    return x * x

print(ray.get([simulate.remote(i) for i in range(10)]))
```

---

## Conclusion

This setup gives you a turnkey distributed compute cluster on AWS: **Deploy → Launch head node → Train at scale**. It pairs the flexibility of EC2 Auto Scaling with Ray's straightforward parallelism so you can grow from a few CPU nodes to GPU fleets without changing application code.

> Fork the template, adjust the instance families, and you have a reusable foundation for scalable ML experiments.

---

## References

- [Key Concepts — Ray 2.49.2](https://docs.ray.io/en/latest/cluster/key-concepts.html)
- [Launching Ray Clusters on AWS — Ray 2.49.2](https://docs.ray.io/en/latest/cluster/vms/user-guides/launching-clusters/aws.html)
- [AWS Builder Center — How to Launch Ray Clusters on AWS](https://builder.aws.com/content/2fLTLKgspNGGpNLOMsx0iFiFqMd/how-to-launch-ray-clusters-on-aws)
