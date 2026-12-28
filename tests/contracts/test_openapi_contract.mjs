import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import YAML from "yaml";

const apiText = await readFile("results/openapi-v1.yaml", "utf8");
const matrix = await readFile("results/02-backend-permission-matrix-and-publication-workflow.md", "utf8");
const dictionary = await readFile("results/02-backend-data-dictionary.md", "utf8");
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

console.log(JSON.stringify({
  status: "PASS",
  openapi: spec.openapi,
  paths: Object.keys(spec.paths).length,
  adminOperations,
  permissionCodes: permissionCodes.size,
  localRefs: "all resolved",
  securityInvariants: "passed"
}, null, 2));
