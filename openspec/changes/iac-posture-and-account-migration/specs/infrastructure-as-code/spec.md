## ADDED Requirements

### Requirement: Terraform exists as an unapplied skeleton that does not manage production
The system SHALL provide a Terraform module at `infra/terraform/` that provisions the
project's core AWS infrastructure — security group, EC2 instance, optional data EBS
volume, Elastic IP, S3 backup bucket, and an instance IAM role — and SHALL document it
as **never applied**: it holds no state, has never been run, and manages none of the
live production resources. Because Terraform can only affect resources present in its
state, an empty-state `apply` SHALL NOT be capable of modifying or destroying the
running production box.

#### Scenario: An operator asks whether Terraform protects production
- **WHEN** an operator or agent consults `CLAUDE.md`, `openspec/specs/deployment/spec.md`, `docs/ops/ec2-server-inventory.md`, or `infra/terraform/README.md` to learn the IaC posture
- **THEN** every one of them SHALL state that the module exists but is unapplied, that its `prevent_destroy` guards therefore protect nothing today, and that every AWS console action against the live box remains unguarded

#### Scenario: Applying from empty state cannot harm the live box
- **GIVEN** `infra/terraform/` has no state file
- **WHEN** `terraform apply` is run against an account that already contains the hand-built production box
- **THEN** Terraform SHALL create new, parallel resources rather than adopting or destroying the existing ones, because the existing resources are absent from its state

### Requirement: The module provisions infrastructure only, not a running application
The system SHALL scope `infra/terraform/` to the infrastructure layer alone. It SHALL
NOT create a VPC (adopting the account default), configure DNS/Route53, clone the
repository, write `.env`, run Docker Compose, install Nginx or certbot, or mount and
format the data EBS volume. Documentation SHALL NOT describe the module as a
"one-click" reproduction of the application; the post-`apply` manual work SHALL be
documented as an explicit, ordered procedure.

#### Scenario: The data volume is never auto-formatted
- **GIVEN** a data EBS volume is attached by Terraform
- **WHEN** the instance boots and `user_data` runs
- **THEN** `user_data` SHALL NOT `mkfs` or mount the data volume, because auto-formatting would reformat — and therefore erase — the database on every re-attach; first-time initialisation SHALL be a deliberate manual step

#### Scenario: An operator plans a new-account migration
- **WHEN** an operator reads `infra/terraform/README.md` to estimate the work
- **THEN** it SHALL state that `apply` yields a bootstrapped but empty box, and SHALL enumerate the remaining manual steps (mount, clone, `.env`, Compose, restore, Nginx/certbot, DNS)

### Requirement: Crown-jewel resources carry destroy guards, and import is the one destructive path
The system SHALL declare `prevent_destroy` on the data EBS volume, the Elastic IP, and
the S3 backup bucket, SHALL reject an `admin_cidr` of `0.0.0.0/0` for SSH, and SHALL
set `ignore_changes = [ami]` so a newer AMI cannot silently replace a live instance.
Documentation SHALL identify `terraform import` as the only workflow capable of
destroying live data, and SHALL require that a post-import `terraform plan` show no
destructive diff before any `apply`.

#### Scenario: A destroy is attempted against guarded resources
- **WHEN** `terraform destroy` is run on a state containing the data volume, Elastic IP, or backup bucket
- **THEN** Terraform SHALL refuse the operation rather than delete them

#### Scenario: An operator considers importing the live box
- **WHEN** an operator reads the import section of `infra/terraform/README.md`
- **THEN** it SHALL warn that the module has known drift from the live box, that a post-import plan showing "replace" would destroy real data, and that `prevent_destroy` is a last line of defence rather than a substitute for reading the plan

### Requirement: The module records where it deliberately differs from production
The system SHALL document every known divergence between `infra/terraform/` and the
audited live box, and SHALL make the data-volume topology selectable via a
`create_data_volume` variable so the module can either provision a dedicated Postgres
volume (the intended, safer layout) or reproduce production's current single-root-disk
shape.

#### Scenario: A reader compares the module to reality
- **WHEN** a reader consults `infra/terraform/README.md`
- **THEN** it SHALL present the audited drift — the live box has no data volume, uses the console-made `launch-wizard-1` security group, and has `ufw` inactive — and SHALL identify the missing data volume as the divergence that matters, since on the live box a lost root volume means total data loss

### Requirement: Account migration is rehearsed before it is needed
The system SHALL require that the new-account migration path be exercised end to end —
`validate`, `plan`, `apply` into a disposable account or region, restore from an
off-box backup, verify the application serves traffic, then tear down — while the
existing production box is still healthy. The rehearsal SHALL be documented, including
that `terraform destroy` will refuse the guarded resources and that they must be
removed by hand once teardown is intended.

#### Scenario: Free-tier expiry forces a migration
- **GIVEN** the AWS free tier is expiring and the project must move to a new account
- **WHEN** the operator follows the migration procedure
- **THEN** the procedure SHALL already have been rehearsed at least once, so that first-time failures are discovered during the rehearsal rather than under deadline

#### Scenario: An operator wants to know what testing costs
- **WHEN** an operator consults `infra/terraform/README.md` before testing
- **THEN** it SHALL state that `validate` and `plan` are free and never mutate AWS, and that a full `apply` rehearsal costs on the order of cents per hour — so cost is not a reason to skip the rehearsal
