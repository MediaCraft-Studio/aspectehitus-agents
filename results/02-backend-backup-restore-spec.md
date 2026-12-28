# Stage 2 — backup and restore specification (draft)

**Status:** proposed operational specification derived from Master Spec §28 and the environment requirements in §29. This document does not select a hosting/storage provider, encryption product, retention period, RPO/RTO target or paid service. No backup system is implemented or configured by this document.

## 1. Mandatory baseline

The Master Spec requires:

- Daily backups.
- A backup before important updates.
- Encryption of backup copies.
- Storage outside the primary server.
- A manual backup action for the owner.
- Ability to download a backup copy.
- Verification that restoration is possible.
- A backup activity log.

A backup is not considered sufficient evidence of recoverability until restoration has been tested. Production must remain independent of the local iMac.

## 2. Scope and consistency

The backup scope must be explicitly inventoried before implementation. At minimum, assess:

- Database contents and schema/migration version.
- Private uploaded originals and derivatives, including quarantine objects that must remain recoverable for their approved lifecycle.
- Application configuration required to restore service, excluding embedded secrets.
- CMS content, translations, portfolio metadata, publication/rights records and audit records.
- Backup manifests, integrity metadata and restore documentation.

Do not silently omit media storage because it is outside the database. Database and object/file storage must be captured with a documented consistency boundary. The exact snapshot/coordination method is provider- and stack-dependent and remains OPEN.

Transient caches and regenerable build artifacts may be excluded only after their exclusion is documented and verified not to lose business data.

## 3. Backup lifecycle

1. A scheduled daily job requests a backup.
2. A pre-update backup is required before important application, schema or infrastructure changes.
3. The backup process records a unique backup ID, start/end timestamps, scope, source environment, schema/application version, completion state and integrity-check result.
4. Backup data is encrypted before or during transfer to a separate storage location.
5. The destination must not be the same primary server or the same failure domain as production.
6. A backup is marked usable only after the configured integrity checks complete.
7. Failed, partial or interrupted backups are marked failed and must not replace the last known good backup.
8. The owner has a documented manual backup operation. Authorization, confirmation and audit requirements must be defined before implementation.
9. The owner can obtain a backup copy through an authenticated, access-controlled process. Download links must not be public or indefinitely reusable.

The exact schedule time, storage region, provider, retention count, backup format, compression, encryption suite and key-management service remain OPEN.

## 4. Encryption and key management

- Encrypt backups in transit and at rest.
- Keep encryption keys separate from backup payloads and separate from the primary application host.
- Do not store plaintext keys in the repository, backup manifest, application logs or the same backup archive they protect.
- Restrict key access to explicitly authorized operational roles and services.
- Define key rotation, recovery, revocation and emergency access procedures before production.
- A restore drill must prove that authorized recovery personnel can retrieve the required key material without weakening ordinary access controls.
- Loss of keys must be treated as a recoverability failure, not bypassed by storing plaintext backup copies.

Algorithm, key custody model, rotation interval and provider remain OPEN pending the hosting/security design.

## 5. Restore lifecycle

Restoration must be rehearsed in an isolated non-production environment before it is relied on for recovery.

1. Select a known backup ID and verify its manifest and integrity status.
2. Confirm the target environment is isolated from production and cannot send live email, publish public media or trigger external side effects.
3. Retrieve the required encrypted database and file/media components.
4. Obtain keys through the approved recovery procedure.
5. Restore database and media components to a mutually consistent point.
6. Apply only the documented compatible migration/restore steps; do not run unreviewed destructive migrations.
7. Run integrity checks: database constraints, expected record relationships, media references, file checksums and application startup/health checks.
8. Verify critical read-only workflows using synthetic or approved test data.
9. Record the outcome, elapsed time, backup ID, software/schema version, failed checks and corrective actions.
10. Keep production unchanged unless a separately approved incident/recovery procedure authorizes a production restore.

Never test destructive restore procedures against production or the only available copy.

## 6. Restore validation checklist

- Database is readable and expected schema version is present.
- Key entity relationships remain valid (for example inquiry-to-attachment after binding, media-to-project, and publication approval-to-asset/version).
- File objects referenced by the database exist where expected.
- Checksums match the backup manifest for files where checksums are recorded.
- Private/quarantined objects remain private after restoration.
- Public media visibility still requires the approved rights/privacy/publication workflow.
- No secrets are exposed in logs, reports or downloaded manifests.
- Admin authentication and permission checks work in the isolated environment.
- Public site can render only the restored published content.
- Email, social posting, external translation and other outbound integrations are disabled or safely stubbed during the drill.

Passing a restore drill demonstrates that the tested backup can be restored in the tested environment; it does not prove a specific RPO/RTO or guarantee recovery from every failure mode.

## 7. Backup log and access control

A backup activity record should include, at minimum:

- Backup ID and operation type (scheduled, pre-update, owner-requested, restore test).
- Initiating actor or service identity.
- Start/end timestamps and final state.
- Source/target environment identifiers.
- Covered components and schema/application version.
- Integrity/restore-check result and safe failure category.
- Correlation ID for operational troubleshooting.

Do not log backup contents, plaintext secrets, encryption keys, credentials or unnecessary personal data.

The Master Spec requires owner-triggered manual backup. Exact roles allowed to view status, download copies, initiate restore drills or authorize production recovery must be approved and represented in the permission model before API implementation. This document does not grant those permissions.

The current OpenAPI contract intentionally defines no backup/restore HTTP routes. The `backup.*` codes are proposed operational permission vocabulary only; they do not imply that a public/admin endpoint, scheduler, storage provider or backup service exists. Whether owner actions are exposed through a protected admin API, hosting control plane or separate operations interface remains OPEN. Any future interface must authenticate the owner, enforce the corresponding permission and record a `BackupOperation`; production restore requires a separately approved incident procedure.

## 8. Proposed acceptance tests

| ID | Scenario | Expected result |
|---|---|---|
| BAK-01 | Daily backup schedule runs | A new backup operation is recorded with a unique ID |
| BAK-02 | Important update is prepared | Update is blocked until a pre-update backup completes or an approved exception is recorded |
| BAK-03 | Backup destination is primary production host | Operation fails policy validation |
| BAK-04 | Backup is transferred or stored | Payload is encrypted; key is not stored alongside payload |
| BAK-05 | Backup is interrupted | Partial copy is marked failed and does not replace last known good backup |
| BAK-06 | Backup integrity check fails | Backup is not marked usable |
| BAK-07 | Owner requests a manual backup | Authorized operation is recorded in the backup log |
| BAK-08 | Unauthorized account requests download | Access is denied and no backup bytes are returned |
| BAK-09 | Restore drill starts | Target is isolated; outbound integrations and public publication are disabled |
| BAK-10 | Database and media are restored | Relationships and file checksums pass the configured validation |
| BAK-11 | Restore test finds missing media or invalid references | Drill is marked failed with a safe diagnostic record |
| BAK-12 | Restored private media is queried publicly | No private/quarantined media becomes public |
| BAK-13 | Backup log is inspected | Actor, time, operation, state and safe result are available without secrets |
| BAK-14 | Restore drill completes | Backup ID, target, versions, checks, result and elapsed time are recorded |
| BAK-15 | Local iMac is unavailable | Production backup and recovery design does not depend on the iMac |

These are proposed acceptance tests, not execution results.

## 9. Open decisions and release gates

- Hosting and separate backup storage provider/failure domain.
- Data residency/region and provider terms.
- Backup scope, snapshot coordination and consistency strategy.
- Encryption algorithm, key custody, rotation and emergency recovery.
- Daily schedule time, pre-update trigger definition and failure alert route.
- Retention periods, deletion and legal/privacy review.
- RPO/RTO objectives and recovery prioritization.
- Owner/admin permissions and confirmation flow for manual backup/download/restore.
- Restore drill frequency, evidence and operational owner.
- Cost and any paid storage; paid services require owner approval.

Do not enable production backup automation or purchase additional storage until the provider, scope, key management, retention and cost are approved. Do not claim production recoverability until a restore drill has passed.
