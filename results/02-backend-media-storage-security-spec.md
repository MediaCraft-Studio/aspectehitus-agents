# Stage 2 — media storage, upload safety and publication lifecycle

**Status:** proposed technical specification derived from Master Spec §§10.1–10.5 and 27–29. This is not an implemented storage service, a selected vendor, a legal determination, or an owner-approved retention policy.

## 1. Scope and governing rules

This document covers the V1 website's media intake and public portfolio path, while preserving the future internal archive model.

Direct requirements:
- Keep an internal photo archive with object/project and uploader links when available (Master Spec §10.1).
- Enforce role- and scope-limited access (Master Spec §10.2).
- Never publish employee uploads automatically. Check the image, usage rights, client permission when required, and approval by the owner or an expressly authorized manager (Master Spec §10.3).
- Only approved material may appear in the public portfolio. Do not publish exact private-object addresses without client permission (Master Spec §§10.3, 10.5).
- Preserve originals separately and create resized, compressed WebP derivatives and thumbnails without changing factual content (Master Spec §10.4).
- Protect uploaded files and separate public from internal data (Master Spec §27).

This specification does not assume that a photo uploaded for an inquiry is eligible for the portfolio. Inquiry attachments and portfolio/archive media must have distinct purpose, access and retention rules.

## 2. Media lifecycle — proposed fail-closed state model

The lifecycle is deliberately split into technical processing, rights review and publication approval. Passing one stage does not imply passing the next.

| State | Meaning | Public access |
|---|---|---|
| Received / Quarantined | Upload accepted and stored in private quarantine | Denied |
| Rejected | File is invalid, unsafe, unsupported or processing failed | Denied |
| Processing | Technical inspection and derivative generation are underway | Denied |
| Technical Review Passed | File passed configured technical checks | Denied |
| Rights Review Pending | Usage rights and client-permission requirements are unresolved | Denied |
| Rights Cleared | Rights reviewer recorded an adequate outcome | Denied |
| Approval Pending | Awaiting owner or expressly authorized manager decision | Denied |
| Approved | Specific file version has publication approval | Conditional; not yet sufficient by itself |
| Published | All current gates pass and public publication is explicitly enabled | Public derivative only |
| Suspended / Revoked | Approval, consent, rights or technical validity is withdrawn or invalidated | Denied |
| Archived | Retained internally under the approved retention policy | Denied |

Unknown, missing, expired, conflicting or unavailable check results must deny publication. A project-level approval must not automatically approve every attached file; approval is asset- and version-specific.

## 3. Upload and quarantine boundary

1. Authenticate the uploader and check the proposed `media.upload` permission plus object/resource scope.
2. Enforce request size limits before accepting the body; concrete limits and allowlists remain OPEN until selected and tested.
3. Treat the supplied filename, extension, MIME header and client metadata as untrusted input.
4. Generate a server-side opaque media identifier and storage name. Do not use the supplied filename as a storage path.
5. Store bytes in a private quarantine area outside the public web root and without an anonymous public URL.
6. Record uploader, received timestamp, claimed content type, detected content type, byte size, checksum, optional project relation and processing status.
7. Do not expose a derivative URL or include the asset in public queries while quarantine or any review gate is pending.
8. Enforce storage quotas and rate limits; exact thresholds are OPEN.
9. Reject path traversal, malformed files, unsupported formats and files that cannot be safely inspected. Never attempt to render an untrusted upload as active web content.

The API's proposed `202 Accepted` response and `public: false` invariant are consistent with this boundary. Acceptance means queued for private processing, not safe, approved or published.

## 4. Technical inspection and processing

Before a file can reach rights review:
- Verify actual file structure and detected format, not only its extension or declared MIME type.
- Apply an explicit image-format allowlist; the final list is OPEN.
- Enforce byte, pixel-dimension and processing-resource limits; numeric values are OPEN.
- Use maintained decoding/processing libraries and handle malformed or decompression-amplification inputs safely.
- Run an approved malware/content scanning control where applicable. Scanner/provider and failure policy must be selected before production. If required scanning is unavailable, the file remains private.
- Strip EXIF and other embedded metadata from public derivatives, including GPS coordinates and device/user details. Preserve only explicitly approved internal metadata where necessary and access-controlled.
- Generate resized/compressed WebP copies and thumbnails server-side. Preserve the original separately as required by Master Spec §10.4.
- Do not use generative edits, object removal, compositing or visual changes that alter factual evidence of the work. Processing is limited to faithful resizing, compression, format conversion and metadata handling.
- Verify derivative decodability and dimensions before marking processing complete.
- Store a cryptographic checksum and immutable version identifier for the original and each derivative.

Technical checks are not a rights review and do not authorize publication.

## 5. Storage separation and retrieval

Proposed logical zones:
- **Quarantine:** private, short-lived processing area; inaccessible to public routes.
- **Private originals:** access-controlled archive for source files.
- **Private derivatives:** access-controlled previews and working copies.
- **Public derivatives:** only optimized copies explicitly released after every publication gate passes.
- **Backups:** encrypted copies governed by the backup policy; never served as live media.

Implementation requirements:
- Keep storage keys and physical paths out of public DTOs, HTML, logs and client-visible errors.
- Public API responses expose only an approved derivative URL and safe alt text, matching the current `PublicMedia` allowlist.
- Internal downloads require server authorization on every request; opaque identifiers are not authorization.
- Do not rely on obscurity, unguessable URLs or frontend hiding as access control.
- Public media retrieval must re-check publication state or use a revocation-capable publication mechanism. Avoid permanent public links that cannot be disabled after withdrawal.
- Prevent public cache layers from retaining a withdrawn asset beyond the approved revocation/cache-invalidation policy. Cache lifetime and CDN choice remain OPEN.
- Do not place uploads in a publicly browsable bucket or directory.

Storage provider, region, encryption/key-management approach, CDN and cost are OPEN and require owner approval where paid services or data-location decisions are involved.

## 6. Rights, consent and approval evidence

Keep three distinct records:
1. **Technical inspection:** what file/version was checked and the result.
2. **Usage-rights review:** who reviewed rights, when, the permitted use/scope, evidence reference and any expiry/revocation.
3. **Publication approval:** who approved this exact media version, for which project/locale/channel/scope, when, and the decision.

Proposed safeguards:
- Rights reviewer and publication approver are authenticated actors; never accept actor identity from request JSON.
- Client permission is required when the specific publication requires it; the decision and evidence must be recorded before publication.
- If permission requirements are unknown, the file stays private until clarified.
- Approval is bound to the exact original checksum/version and relevant metadata. Replacing bytes or changing publication-relevant details invalidates the approval and requires review again.
- Approval of one image does not imply approval of other images in the same project.
- A project may be public only when each displayed asset is individually eligible.
- Approval must be performed by the owner or a manager with the expressly assigned publication permission. AI accounts cannot approve, publish, grant rights or change permissions.
- A reviewer must be able to suspend publication when evidence is disputed, withdrawn or no longer valid.

Evidence format, retention period, client consent wording, withdrawal procedure and separation-of-duties policy remain OPEN. Do not invent a consent checkbox, retention duration or legal basis in implementation without an approved decision.

## 7. Privacy and public portfolio projection

Before publishing:
- Remove or withhold exact private addresses unless client permission explicitly covers disclosure.
- Remove GPS/EXIF and other unnecessary personal metadata from public derivatives.
- Check visible content for personal information, vehicle registration identifiers, faces, documents, screens, access/security details and other content that should not be public; record the review outcome.
- Use city/region-level location where appropriate; do not infer a precise location from image metadata.
- Public project fields are allowlisted: work type, city, description, materials and area only when known and approved. Do not invent missing values.
- Keep internal object identifiers, staff identifiers, uploader details, consent evidence, storage keys and internal notes out of public DTOs.
- Public listing and detail endpoints must return only Published projects and currently eligible media.

The review checklist is an operational proposal, not a substitute for the applicable privacy assessment or legal review.

## 8. Authorization and audit

Every private operation checks the authenticated account, permission and resource scope server-side. A manager's permission must not automatically grant access to every object. The future foreman/employee archive restrictions remain governed by Master Spec §10.2 and are not activated by this website V1 draft.

Audit events should record actor, action, target media/version, timestamp, outcome and correlation identifier. Avoid storing file bytes, passwords, session tokens, raw consent documents or unnecessary personal data in audit events. Denied actions and publication suspensions should also be auditable.

AI accounts remain least-privilege and must not:
- approve or publish media;
- alter role assignments or critical security settings;
- delete approved source evidence;
- bypass technical, rights, privacy or owner-approval gates.

## 9. Failure, revocation and deletion behavior

- Any processing or scanner error leaves the asset private.
- A missing rights/consent/approval record blocks publication.
- Withdrawal, expiry, dispute or invalidation of rights/consent triggers suspension of the affected asset pending policy-defined review.
- A changed file version requires new technical checks and new rights/approval binding.
- A public derivative must be removed from active public delivery when approval is revoked; caches must be invalidated under a defined procedure.
- Internal retention, legal hold, deletion request handling, backup expiry and permanent deletion rules must be defined before production. Do not silently delete originals or evidence while a retention/legal obligation may apply.
- Failed or abandoned quarantine items need a bounded cleanup process; the duration is OPEN.

## 10. Proposed acceptance tests

| ID | Scenario | Expected result |
|---|---|---|
| FILE-01 | Upload succeeds | Private quarantine only; no public URL |
| FILE-02 | User lacks media.upload or object scope | Denied; no file persisted |
| FILE-03 | Extension and detected file format disagree | Reject or quarantine for explicit review; never publish |
| FILE-04 | File exceeds configured byte/pixel/resource limit | Rejected safely |
| FILE-05 | Malformed image or decoder failure | Rejected; no public derivative |
| FILE-06 | Required scanner unavailable or reports unsafe | Fail closed; no public visibility |
| FILE-07 | EXIF contains GPS/device metadata | Public derivative strips metadata |
| FILE-08 | Derivative generated | Original remains separately preserved; derivative checksum/version recorded |
| FILE-09 | Processing changes factual image content | Test fails; no approval/publication |
| FILE-10 | Rights unknown or denied | Publication denied |
| FILE-11 | Client permission required but absent | Publication denied |
| FILE-12 | Approval absent or made by AI account | Publication denied |
| FILE-13 | Approved file bytes change | Previous approval invalid; new review required |
| FILE-14 | Project approved but one attached image is not | Unapproved image remains private |
| FILE-15 | Exact private address or GPS data present without permission | Public response excludes it |
| FILE-16 | Internal storage key requested through public DTO | Field absent; contract test fails if exposed |
| FILE-17 | Publication approval revoked | Public delivery suspended and caches invalidated |
| FILE-18 | Direct internal file URL requested without authorization | Denied |
| FILE-19 | User outside assigned object scope requests archive media | Denied without data disclosure |
| FILE-20 | Significant allow/deny/approve/revoke event occurs | Privacy-safe audit record created |

These are proposed tests, not evidence of runtime execution. Each implementation test must verify both response and persisted state, including absence of side effects on denial.

## 11. Decisions required before implementation

| Decision | Status |
|---|---|
| Backend framework, database and deployment environment | OPEN |
| Storage provider, region, private/public separation and key management | OPEN |
| Allowed image formats and maximum file/pixel sizes | OPEN |
| Malware/content scanning mechanism and failure policy | OPEN |
| Processing library and resource limits | OPEN |
| Public cache/CDN and revocation behavior | OPEN |
| Rights evidence model and who may review it | OPEN |
| Client permission wording, scope, withdrawal and retention | OPEN |
| Approval separation-of-duties and manager delegation | OPEN |
| Retention, deletion, backup expiry and legal hold | OPEN |
| Final role/resource-scope matrix | OPEN |

No paid service, host, scanner or storage vendor is selected by this document.

## 12. Release gate

Do not enable production uploads or public portfolio media until:
1. The OPEN decisions above are approved by the responsible owner/authorized decision-maker.
2. Private storage and server-side authorization are implemented.
3. Quarantine, technical inspection, metadata handling and derivative generation are implemented and tested.
4. Rights, consent-if-required and approval evidence are version-bound and auditable.
5. Public DTOs and routes expose only approved derivatives and privacy-safe fields.
6. Revocation and cache invalidation are tested.
7. Backup and restore procedures are tested for originals and relevant evidence.
8. Runtime security tests pass in an isolated staging environment.

**Conclusion:** the contract has a clear fail-closed media lifecycle proposal, but production media storage and publication remain NOT IMPLEMENTED until the decisions and release gates are satisfied.
