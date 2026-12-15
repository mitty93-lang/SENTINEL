# VaultRetentionReceipt v0.1.0

Review saved AWS Backup vault lock declarations against approved lower and upper retention bounds. Flags an unconfirmed lock or an irreversible lock date still in the future, independently of the retention settings. This is a documentary check, not a test of actual recovery points, effective immutability or retention enforcement.

Run `python -I tool.py example.json` with Python 3.10+. Normalize authorized saved status into the sample shape with an opaque vault label. Convert the lock date to UTC minute precision before input, or use null if not present. The sample passes with an elapsed lock date and retention inside policy. Moving the lock date after the as-of timestamp flags review. Exit 0 meets declared criteria; 1 review; 2 invalid data. The program never queries AWS, changes settings, or accesses vault contents.

[AWS DescribeBackupVault field reference](https://docs.aws.amazon.com/aws-backup/latest/APIReference/API_DescribeBackupVault.html). Catalogue SEN-OF-11-01, cloud security assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
