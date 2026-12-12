# SENTINEL CloudFormation S3 Configuration Gate v0.1.0

SEN-CLOUD-001: Check a local CloudFormation JSON template for explicitly declared S3 public-access blocking, default server-side encryption and enabled versioning. The gate reads the template only. It does not deploy resources, use credentials, read a live AWS account, or interpret CloudFormation expressions.

```
python tool.py template.json
python -m unittest -v
```

Python 3.10+, standard library. Exit 0 means every declared S3 bucket passes these checks. Exit 1 means a required setting was missing, unresolved, or did not pass. Exit 2 rejects malformed inputs or templates without an S3 bucket. Account defaults and controls defined outside the template are not evaluated.

[CloudFormation S3 resource reference](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-s3-bucket.html)

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).
