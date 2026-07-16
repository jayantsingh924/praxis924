## MODIFIED Requirements

### Requirement: EC2 host infrastructure is provisioned manually, with no automated protection for the data volume
The system SHALL treat the EC2 instance, Elastic IP, and security group as manually
provisioned via the AWS console, per `docs/plans/aws-ec2-deployment-plan.md`. A
Terraform module SHALL exist at `infra/terraform/`, but it SHALL be documented as
**unapplied** — holding no state and managing none of the live resources — so its
`prevent_destroy` guards protect nothing on the running box and every console operation
against it remains unguarded and unreviewable (there is no `terraform plan` diff to
read first).

There SHALL NOT be any claim that the database occupies a separate data EBS volume.
Per the 2026-07-15 live audit (`docs/ops/ec2-server-inventory.md` §4), the host has
exactly **one** disk — a 50 GiB gp3 root volume — and Postgres lives in the
`praxis924_pgdata` Docker named volume on it. Losing the root volume or the instance
therefore destroys the database, and no volume-level detach/re-attach discipline
mitigates this.

#### Scenario: No automated safeguard exists against destroying production data
- **GIVEN** an operator is performing an infrastructure change via the AWS console (e.g. replacing the instance, resizing, or modifying the security group)
- **WHEN** the operation would terminate or replace the instance, or delete its root volume
- **THEN** nothing in the system stops it — the unapplied Terraform module offers no protection, and because the database shares the root volume, the operator must have a verified off-box backup before proceeding rather than relying on preserving a data volume

#### Scenario: An operator looks for the data EBS volume described by older docs
- **GIVEN** documentation or memory asserts that the DB is isolated on a separate data EBS volume
- **WHEN** the operator inspects the host with `lsblk` and `docker volume ls`
- **THEN** they SHALL find a single root disk and the `praxis924_pgdata` Docker volume on it, and the separate-data-volume claim SHALL be treated as false — it was disproved by the 2026-07-15 audit and corrected in `CLAUDE.md` and the server inventory

#### Scenario: Infrastructure is stood up in a fresh AWS account
- **GIVEN** the project must move to a new AWS account (e.g. on free-tier expiry)
- **WHEN** the operator provisions that account's infrastructure
- **THEN** they MAY use `infra/terraform/` to create the infra layer, and SHALL then complete the application layer manually per `docs/plans/aws-ec2-deployment-plan.md`, because the module deliberately excludes DNS, `.env`, the repo clone, Compose, Nginx/certbot, and the data-volume mount
