import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import YAML from "yaml";

const apiText = await readFile("results/openapi-v1.yaml", "utf8");
const matrix = await readFile("results/02-backend-permission-matrix-and-publication-workflow.md", "utf8");
const dictionary = await readFile("results/02-backend-data-dictionary.md", "utf8");
const erd = await readFile("results/02-backend-data-model-erd.md", "utf8");
const backupSpec = await readFile("results/02-backend-backup-restore-spec.md", "utf8");
const coreSpec = await readFile("results/02-backend-database-api-spec.md", "utf8");
const securityReview = await readFile("results/02-backend-contract-security-review.md", "utf8");
const spec = YAML.parse(apiText, { uniqueKeys: true });

assert.equal(spec.openapi, "3.1.0", "OpenAPI version must be 3.1.0");
assert.ok(spec.paths && Object.keys(spec.paths).length > 0, "API paths must exist");

function resolvePointer(root, pointer) {
  assert.ok(pointer.startsWith("#/"), `Only local JSON pointers are allowed: ${pointer}`);
  return pointer.slice(2).split("/").map(part => part.replaceAll("~1", "/").replaceAll("~0", "~"))
    .reduce((value, key) => {
      assert.ok(value && Object.hasOwn(value, key), `Unresolved reference: ${pointer}`);
      return value[key];
    }, root);
}

function visit(value) {
  if (!value || typeof value !== "object") return;
  if (typeof value.$ref === "string") resolvePointer(spec, value.$ref);
  for (const child of Object.values(value)) visit(child);
}
visit(spec);

const permissionCodes = new Set();
let adminOperations = 0;
for (const [path, pathItem] of Object.entries(spec.paths)) {
  for (const [method, operation] of Object.entries(pathItem)) {
    if (!["get", "post", "put", "patch", "delete", "options", "head"].includes(method)) continue;
    if (path.includes("/admin/")) {
      adminOperations++;
      if (path !== "/api/v1/admin/auth/login") {
        assert.ok(Array.isArray(operation.security) && operation.security.length > 0,
          `Admin operation lacks authentication: ${method.toUpperCase()} ${path}`);
      }
    }
    if (operation["x-required-permission"]) permissionCodes.add(operation["x-required-permission"]);
  }
}
assert.ok(adminOperations >= 20, "Expected administrative API coverage");
assert.ok(permissionCodes.size >= 20, "Expected permission codes on protected operations");

for (const code of permissionCodes) {
  assert.ok(matrix.includes(code), `Permission matrix is missing ${code}`);
  assert.ok(dictionary.includes(code), `Data dictionary is missing ${code}`);
}

const material = spec.components.schemas.MaterialPublic;
assert.ok(material, "MaterialPublic schema must exist");
for (const forbidden of ["price", "public_price", "internal_price", "cost"]) {
  assert.ok(!Object.keys(material.properties ?? {}).some(key => key.toLowerCase() === forbidden),
    `Public material schema exposes forbidden field: ${forbidden}`);
}
assert.equal(
  spec.components.schemas.MediaUploadAcceptedResponse.properties.data.properties.public.const,
  false,
  "Uploaded media must remain private by default"
);
assert.match(
  spec.paths["/api/v1/admin/publication-approvals"].post.description,
  /AI accounts cannot approve publication/i,
  "AI accounts must not approve media publication"
);
assert.match(
  spec.paths["/api/v1/public/portfolio"].get.description,
  /rights, consent-if-required, privacy and approval checks/i,
  "Public portfolio must require rights, consent, privacy and approval checks"
);
assert.ok(
  spec.paths["/api/v1/public/materials"].get.description.includes("must not contain prices"),
  "Public material endpoint must prohibit prices"
);
assert.ok(
  spec.paths["/api/v1/admin/users/{userId}/roles"].put.description.includes("AI accounts are always denied"),
  "AI accounts must not assign roles"
);


const schemas = spec.components.schemas;
const properties = name => Object.keys(schemas[name]?.properties ?? {});
const required = name => schemas[name]?.required ?? [];
const inquiryAttachmentUpload = spec.paths["/api/v1/public/inquiry-attachments"]?.post;
assert.ok(inquiryAttachmentUpload, "Public inquiry attachment upload route must exist");

// Public DTOs are allowlists: internal location, approval, storage and pricing data stay private.
for (const name of ["MaterialPublic", "PortfolioProjectPublic", "PublicMedia", "PagePublic", "ArticlePublic"]) {
  assert.equal(schemas[name]?.additionalProperties, false, `${name} must reject undeclared public fields`);
}
for (const name of ["MaterialPublic", "PortfolioProjectPublic", "PublicMedia"]) {
  for (const key of properties(name)) {
    assert.ok(!/(^|_)(price|cost|storage_key|internal_path|approval|consent_evidence|exact_address|gps|employee_id)(_|$)/i.test(key),
      `${name} exposes a private field: ${key}`);
  }
}
assert.ok(!properties("PortfolioProjectPublic").includes("address"),
  "Public portfolio DTO must not expose a street address");
assert.deepEqual(properties("PublicMedia").sort(), ["alt", "url"],
  "Public media must expose only derivative URL and alt text");
assert.ok(!properties("PublicationApprovalCreate").some(key => /actor|decided_by|user_id/i.test(key)),
  "Publication actor must come from the authenticated session, not request data");
assert.ok(!properties("PublicationApprovalResponse").some(key => /actor|decided_by|user_id/i.test(key)),
  "Publication response must not expose actor identifiers");
assert.ok(required("InquiryCreate").includes("phone"), "Inquiry phone must be required");
assert.ok(!required("InquiryCreate").includes("email"), "Inquiry email must remain optional");
assert.ok(required("InquiryCreate").includes("consent"), "Inquiry must acknowledge the privacy notice");
assert.deepEqual(required("InquiryCreate").filter(key => ["name", "phone", "service_id", "city_or_address", "preferred_contact_method", "consent"].includes(key)).sort(),
  ["city_or_address", "consent", "name", "phone", "preferred_contact_method", "service_id"],
  "All required inquiry fields must remain present");
assert.equal(schemas.InquiryCreate.properties.consent.properties.accepted.const, true,
  "Privacy notice acknowledgement must be affirmative");
assert.ok(schemas.InquiryCreate.properties.consent.required.includes("notice_version"),
  "Consent evidence must identify the notice version");
assert.deepEqual(schemas.InquiryCreate.properties.preferred_contact_method.enum, ["phone", "email", "telegram"],
  "Inquiry contact preference must use supported response channels");
const emailPreferenceRule = schemas.InquiryCreate.allOf?.find(rule =>
  rule.if?.properties?.preferred_contact_method?.const === "email");
assert.ok(emailPreferenceRule, "Email contact preference must have a conditional validation rule");
assert.ok(emailPreferenceRule.then?.required?.includes("email"),
  "Email must be required when email is the selected contact channel");
assert.equal(emailPreferenceRule.then?.properties?.email?.type, "string",
  "Email contact preference must reject a null email");
const adminInquiryRequired = required("AdminInquiry");
for (const field of ["city_or_address", "preferred_contact_method", "status"]) {
  assert.ok(adminInquiryRequired.includes(field), `Admin inquiry response must include required field: ${field}`);
}
assert.deepEqual(schemas.AdminInquiry.properties.preferred_contact_method.enum, ["phone", "email", "telegram"],
  "Admin inquiry contact preference must use the same channel enum");
assert.deepEqual(schemas.AdminInquiry.properties.status.enum,
  ["received", "in_progress", "awaiting_client", "closed", "archived"],
  "Admin inquiry status enum must be explicit and consistent with update contract");
assert.deepEqual(inquiryAttachmentUpload.responses["202"].content["application/json"].schema.$ref,
  "#/components/schemas/InquiryAttachmentUploadAcceptedResponse",
  "Inquiry upload must return the private acceptance envelope");
assert.ok(inquiryAttachmentUpload.responses["429"], "Anonymous inquiry attachment upload must document rate limiting");
assert.ok(properties("InquiryCreate").includes("email"), "Inquiry email field must remain available");
assert.ok(properties("InquiryCreate").includes("attachment_ids"), "Inquiry may reference optional private attachments");
assert.ok(!required("InquiryCreate").includes("attachment_ids"), "Inquiry attachments must remain optional");
const inquiryAttachmentEntity = erd.split("INQUIRY_ATTACHMENT {")[1]?.split("}")[0] ?? "";
assert.match(inquiryAttachmentEntity, /inquiry_id nullable_identifier/,
  "Inquiry attachment must support private pre-submission quarantine before binding");
assert.match(erd, /not a `MediaAsset`/,
  "Inquiry intake attachments must remain separate from the portfolio media archive");
assert.deepEqual(inquiryAttachmentUpload.security, [], "Inquiry attachment upload is a public form operation");
assert.match(inquiryAttachmentUpload.description, /private.*quarantine/i, "Inquiry attachments must enter private quarantine");
assert.match(inquiryAttachmentUpload.description, /never a URL or storage key/i, "Inquiry upload response must not expose storage location");
assert.deepEqual(properties("InquiryAttachmentUploadAccepted"), ["attachment_id", "status"],
  "Inquiry attachment acceptance must expose only an opaque ID and state");
assert.ok(!properties("AdminSession").some(key => /password|token|secret|credential/i.test(key)),
  "Session profile must not expose credentials or secrets");
assert.ok(
  schemas.PageBlock.description?.includes("OPEN") &&
  schemas.PageBlock.properties?.content?.additionalProperties === true,
  "Unspecified CMS block payload must remain explicitly OPEN, not silently treated as a closed contract"
);
assert.ok(
  schemas.ContactResponse.properties.data.description?.includes("OPEN") &&
  schemas.ContactResponse.properties.data.additionalProperties === true,
  "Public contact DTO must remain explicitly OPEN until owner-approved fields are defined"
);
assert.ok(
  schemas.AdminPage.properties.versions.items.additionalProperties === true,
  "Admin page version summaries remain an explicit implementation gate until allowlisted"
);
assert.match(dictionary, /preferred_contact_method=email[\s\S]*условно обязательным/,
  "Data dictionary must document conditional email requirement");


const adminPaths = Object.entries(spec.paths).filter(([path]) => path.startsWith("/api/v1/admin/"));
const authExemptions = new Set([
  "POST /api/v1/admin/auth/login",
  "GET /api/v1/admin/auth/session",
  "POST /api/v1/admin/auth/logout"
]);
let checkedAdminOperations = 0;
for (const [path, pathItem] of adminPaths) {
  for (const [method, operation] of Object.entries(pathItem)) {
    if (!["get", "post", "put", "patch", "delete"].includes(method)) continue;
    checkedAdminOperations++;
    const key = `${method.toUpperCase()} ${path}`;
    if (key === "POST /api/v1/admin/auth/login") {
      assert.deepEqual(operation.security, [], "Login is the sole intentionally unauthenticated admin route");
    } else {
      assert.ok(Array.isArray(operation.security) && operation.security.length > 0,
        `Administrative operation must require a session: ${key}`);
    }
    if (!authExemptions.has(key)) {
      assert.ok(operation["x-required-permission"],
        `Administrative operation must declare a permission code: ${key}`);
    }
  }
}
assert.ok(checkedAdminOperations >= 25, "Expected broad protected administrative operation coverage");

const permissionSection = matrix.split("## 3. Словарь разрешений")[1]?.split("## 4.")[0] ?? "";
const permissionCodesInMatrix = [...permissionSection.matchAll(/^\|\s*([a-z][a-z0-9._]+)\s*\|/gm)].map(match => match[1]);
for (const code of permissionCodesInMatrix) {
  assert.ok(dictionary.includes(code), `Permission dictionary is missing matrix code ${code}`);
}

const dictionarySection = dictionary.split("## 8.1. Коды разрешений API — проектный словарь")[1]?.split("## 9.")[0] ?? "";
const permissionCodesInDictionary = [...dictionarySection.matchAll(/^\|\s*([a-z][a-z0-9._]+)\s*\|/gm)].map(match => match[1]);
assert.equal(new Set(permissionCodesInMatrix).size, permissionCodesInMatrix.length,
  "Permission matrix must not contain duplicate permission codes");
assert.equal(new Set(permissionCodesInDictionary).size, permissionCodesInDictionary.length,
  "Permission dictionary must not contain duplicate permission codes");
assert.deepEqual([...permissionCodesInDictionary].sort(), [...permissionCodesInMatrix].sort(),
  "Permission dictionary and matrix must contain exactly the same permission codes");
const backupPermissionCodes = [
  "backup.status.read",
  "backup.create.manual",
  "backup.download",
  "backup.restore.test"
];
for (const code of backupPermissionCodes) {
  assert.ok(permissionCodesInMatrix.includes(code), `Backup permission matrix is missing ${code}`);
  assert.ok(permissionCodesInDictionary.includes(code), `Backup data dictionary is missing ${code}`);
}
assert.match(backupSpec, /outside the primary server/i, "Backup spec must require off-host storage");
assert.match(backupSpec, /restore.*tested|restoration has been tested/i, "Backup spec must require restore verification");
assert.match(backupSpec, /isolated non-production environment/i, "Restore drills must be isolated from production");
assert.match(erd, /NOTIFICATION_OUTBOX\s*\{/,
  "ERD must model the transactional notification outbox");
assert.match(erd, /NOTIFICATION_OUTBOX \|\|--o\{ NOTIFICATION_ATTEMPT/,
  "Notification delivery attempts must belong to an outbox event");
assert.match(erd, /NOTIFICATION_ATTEMPT\s*\{\s*id identifier\s*outbox_id identifier/,
  "Notification attempts must reference their outbox event, not duplicate inquiry linkage");
assert.match(erd, /BACKUP_OPERATION\s*\{/,
  "ERD must model backup and restore activity records");
assert.match(dictionary, /### 6\.5 NotificationOutbox/,
  "Data dictionary must define the notification outbox");
assert.match(dictionary, /### 6\.6 BackupOperation/,
  "Data dictionary must define backup operation records");
assert.match(coreSpec, /\| NotificationOutbox \|/,
  "Core database spec must include NotificationOutbox");
assert.match(coreSpec, /\| BackupOperation \|/,
  "Core database spec must include BackupOperation");
assert.match(backupSpec, /current OpenAPI contract intentionally defines no backup\/restore HTTP routes/i,
  "Backup spec must state that operational API boundary remains OPEN");
assert.ok(!Object.keys(spec.paths).some(path => /backup|restore/i.test(path)),
  "Do not expose backup/restore routes before the operational control plane is approved");

let checkedPublicOperations = 0;
for (const [path, pathItem] of Object.entries(spec.paths)) {
  if (!path.startsWith("/api/v1/public/")) continue;
  for (const [method, operation] of Object.entries(pathItem)) {
    if (!["get", "post", "put", "patch", "delete"].includes(method)) continue;
    checkedPublicOperations++;
    assert.deepEqual(operation.security, [],
      `Public operation must explicitly declare anonymous access: ${method.toUpperCase()} ${path}`);
  }
}
assert.ok(checkedPublicOperations >= 10, "Expected explicit anonymous access on public API operations");
for (const [path, method, phrase] of [
  ["/api/v1/admin/page-versions/{versionId}/approve", "post", /AI accounts cannot approve/i],
  ["/api/v1/admin/page-versions/{versionId}/publish", "post", /AI accounts cannot publish/i],
  ["/api/v1/admin/publication-approvals", "post", /AI accounts cannot approve publication/i],
  ["/api/v1/admin/users/{userId}/roles", "put", /AI accounts are always denied/i],
  ["/api/v1/admin/access/roles/{roleId}/permissions", "put", /AI accounts are denied/i]
]) {
  assert.match(spec.paths[path]?.[method]?.description ?? "", phrase,
    `Critical action lacks explicit AI prohibition: ${method.toUpperCase()} ${path}`);
}
assert.ok(spec.paths["/api/v1/admin/page-versions/{versionId}/submit-review"]?.post,
  "CMS must expose an explicit submit-for-review transition");
assert.ok(spec.paths["/api/v1/admin/page-versions/{versionId}/approve"]?.post,
  "CMS must expose an explicit approval transition");
assert.ok(spec.paths["/api/v1/admin/page-versions/{versionId}/publish"]?.post,
  "CMS must expose a separate publication transition");
assert.ok(spec.paths["/api/v1/admin/auth/session"]?.get?.security?.length,
  "Session profile must be protected");
assert.ok(spec.paths["/api/v1/admin/auth/logout"]?.post?.security?.length,
  "Logout must require the current session");
assert.ok(spec.paths["/api/v1/admin/auth/login"]?.post?.responses?.["429"],
  "Login contract must expose rate limiting response");

// Concurrency/integrity audit documentation gates. These are specification checks, not runtime race tests.
assert.match(securityReview, /Concurrency and integrity audit — contract-level findings/);
assert.match(securityReview, /compare-and-write is atomic/i);
assert.match(securityReview, /Inquiry attachment binding needs an explicit atomicity boundary/i);
assert.match(securityReview, /Outbox worker concurrency is not specified/i);
assert.match(securityReview, /Inquiry updates lack an explicit lost-update guard/i);
assert.match(securityReview, /at most one succeeds/i);
assert.match(securityReview, /Static CI can only guard that these requirements remain documented/i);
assert.ok(spec.paths["/api/v1/admin/page-versions/{versionId}/approve"]?.post?.responses?.["409"],
  "CMS approval must expose a conflict response");
assert.ok(spec.paths["/api/v1/admin/page-versions/{versionId}/publish"]?.post?.responses?.["409"],
  "CMS publication must expose a conflict response");
assert.ok(spec.paths["/api/v1/admin/publication-approvals"]?.post?.responses?.["409"],
  "Media publication decisions must expose a conflict response");
assert.ok(spec.paths["/api/v1/admin/inquiries/{inquiryId}"]?.patch,
  "Admin inquiry update operation must remain present");
assert.ok(spec.paths["/api/v1/public/inquiries"]?.post,
  "Public inquiry creation operation must remain present");


// Cross-artifact coverage gates: prose-only operations must not be mistaken for OpenAPI endpoints.
assert.match(securityReview, /Cross-artifact consistency audit — API routes, permissions and data model/);
assert.match(securityReview, /narrative API route inventory is broader than the machine-readable OpenAPI contract/i);
assert.match(securityReview, /Translation resource identity differs between artifacts/i);
assert.match(securityReview, /only machine-readable proposed API surface/i);
assert.match(securityReview, /reserved vocabulary only/i);
for (const deferredPath of [
  "/api/v1/admin/pages/{id}/archive",
  "/api/v1/admin/page-versions/{id}/restore",
  "/api/v1/admin/translations/{id}/submit-review",
  "/api/v1/admin/media/{id}",
  "/api/v1/admin/media/{id}/submit-publication",
  "/api/v1/admin/publication-approvals/{id}/revoke"
]) {
  assert.ok(!spec.paths[deferredPath],
    `Narrative-only route must not be mistaken for a machine-readable endpoint: ${deferredPath}`);
}
const openApiPermissionSet = new Set(permissionCodes);
for (const reservedCode of [
  "cms.page.archive", "cms.page.restore_version", "media.archive.read",
  "media.metadata.edit", "media.publication.revoke",
  "backup.status.read", "backup.create.manual", "backup.download",
  "backup.restore.test", "system.critical_settings.manage"
]) {
  assert.ok(matrix.includes(reservedCode) && dictionary.includes(reservedCode),
    `Reserved permission vocabulary must remain documented in matrix and dictionary: ${reservedCode}`);
}
assert.ok(!openApiPermissionSet.has("media.publication.revoke"),
  "Revocation permission must not imply a revoke endpoint exists before its route is specified");

console.log(JSON.stringify({
  status: "PASS",
  openapi: spec.openapi,
  paths: Object.keys(spec.paths).length,
  adminOperations,
  permissionCodes: permissionCodes.size,
  localRefs: "all resolved",
  securityInvariants: "passed",
  publicDtoAllowlistChecks: "passed",
  privacyAndSessionChecks: "passed",
  cmsBlockSchema: "explicitly OPEN pending approved block catalog",
  adminOperations: checkedAdminOperations,
  adminPermissionCoverage: "passed",
  matrixDictionarySync: "passed",
  criticalAiDenials: "passed",
  cmsWorkflowTransitions: "passed"
}, null, 2));
