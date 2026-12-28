# Stage 2 — CMS block catalog proposal

**Status:** proposed finite content model for review. Master Spec §11 requires a visual component editor, reordering, text/image/headline/CTA editing, allowed color settings, visibility controls, responsive settings, desktop/tablet/mobile preview, drafts, versions and approval workflow. It does not define a final block catalogue or JSON schemas. Therefore every block name and field below is a PROPOSAL, not an owner-approved product decision.

## 1. Security objective

The current generic `PageBlock.content` object is explicitly OPEN and must not be exposed as a production-safe content contract.

Before CMS implementation:
- Replace arbitrary object payloads with a finite discriminated union of approved block types.
- Validate every block on create, update, import, restore and publish.
- Reject unknown block types, unknown fields, invalid enum values, excessive lengths, invalid URLs and unsupported nesting.
- Render known fields through framework escaping. Do not support arbitrary HTML, JavaScript, CSS, iframe/embed snippets, event handlers, or arbitrary component names.
- Keep layout and styling options bounded to predefined tokens and responsive presets.
- Store locale-specific content in reviewed versions; translation generation creates Draft only.
- Public rendering reads only a Published page version and only supported block schemas.

## 2. Candidate V1 block types

This is a minimal proposed catalogue derived from the current site sections and Master Spec §11.2. The owner may revise the catalogue before implementation.

| Type | Purpose | Proposed content |
|---|---|---|
| `hero` | Main page introduction | Eyebrow, heading, body, primary CTA, optional approved image |
| `rich_text` | Text section | Heading, plain rich-text paragraphs, optional alignment token |
| `image` | Single image/illustration | Media asset ID, alt text, optional caption |
| `text_image` | Text paired with image | Heading, body, media asset ID, alt text, image position preset |
| `service_grid` | Service cards | Heading and bounded list of service references |
| `materials_intro` | Materials catalogue introduction | Heading, explanatory text, optional CTA |
| `portfolio_grid` | Approved project cards | Heading, bounded filters and approved project references |
| `equipment_list` | Equipment presentation | Heading and bounded list of public equipment references |
| `faq_list` | Frequently asked questions | Heading and bounded question/answer entries |
| `contact_cta` | Contact/request section | Heading, body, CTA destination preset; no arbitrary form action |

No arbitrary block nesting is proposed for V1. A page is an ordered list of these blocks. Any new block type requires a schema version, renderer, validation rules, tests and review before it is accepted.

## 3. Shared schema rules

Proposed common constraints:
- Every block has a server-generated stable `id`, a fixed `type`, a schema `version` and an explicit `visible` boolean.
- Ordering is represented by the page-version block array; clients cannot choose privileged identifiers or ownership fields.
- Text fields are plain text unless a separately approved limited rich-text grammar is adopted. Raw HTML is not accepted.
- CTA targets use an allowlisted internal route or approved external HTTPS URL. No `javascript:`, `data:`, protocol-relative, arbitrary redirect or unvalidated URL.
- Images reference media asset IDs. A client cannot submit a storage key or arbitrary filesystem path. Server authorization and publication eligibility are checked for every referenced asset.
- Alt text is required for meaningful images. Decorative images must be explicitly marked decorative and use an empty alt value.
- Color settings use a small allowlist of design tokens, not arbitrary CSS values.
- Responsive settings use enumerated presets (for example: stack, split, hide-on-small-screen) and cannot contain CSS, selectors, scripts or arbitrary breakpoints.
- Lists have explicit minimum/maximum item counts and per-field length limits. Numeric limits must be set and tested before implementation.
- Unknown fields are rejected (`additionalProperties: false` equivalent).
- Locale is attached to the page version or translation record, not silently inferred from arbitrary block content.

## 4. Proposed per-block field allowlists

These are logical fields, not final OpenAPI/JSON Schema or database types.

### `hero`
- `eyebrow?`: short plain text.
- `heading`: required plain text.
- `body?`: plain text.
- `image_media_id?`: approved media reference; public renderer still checks eligibility.
- `image_alt?`: required when image is meaningful.
- `primary_cta?`: object with `label` and allowlisted `target`.
- `layout_preset?`: enum only.

### `rich_text`
- `heading?`: plain text.
- `paragraphs`: bounded array of plain-text strings.
- `alignment?`: enum such as start/center.
- No raw HTML, embedded media, links or nested arbitrary blocks in V1.

### `image`
- `media_id`: media asset ID.
- `alt`: plain text, required unless explicitly decorative.
- `decorative?`: boolean.
- `caption?`: plain text.
- `aspect_preset?`: enum only.

### `text_image`
- `heading`: plain text.
- `body`: plain text.
- `media_id`: media asset ID.
- `alt`: plain text.
- `image_position?`: enum left/right; responsive renderer may stack on small screens.
- `cta?`: allowlisted CTA object.

### `service_grid`
- `heading`: plain text.
- `service_refs`: bounded array of service IDs/slugs that are active and public.
- Card title and URL are resolved from the public service record; do not duplicate arbitrary route targets in block data.

### `materials_intro`
- `heading`: plain text.
- `body`: plain text.
- `cta?`: allowlisted CTA object.
- Public material prices must not be added to this block.

### `portfolio_grid`
- `heading`: plain text.
- `project_refs?`: bounded array of project IDs that pass public publication checks.
- `service_filter?`, `city_filter?`, `object_type_filter?`: allowlisted filter values.
- The block cannot force visibility of a project or media item that is not Published/eligible.

### `equipment_list`
- `heading`: plain text.
- `equipment_refs`: bounded array of public equipment record IDs.
- Internal assignment, availability, responsible employee and object location fields are never accepted.

### `faq_list`
- `heading`: plain text.
- `items`: bounded array of objects with required plain-text `question` and `answer`.
- Arbitrary HTML and script-bearing markup are rejected.

### `contact_cta`
- `heading`: plain text.
- `body?`: plain text.
- `cta_label`: plain text.
- `target`: fixed internal contact route or approved mail/phone link type.
- It cannot supply an arbitrary form endpoint, webhook or external data recipient.

## 5. Page version and publication workflow

The block catalogue does not replace the required CMS states from Master Spec §11.4:
- Draft
- Pending Review
- Approved
- Published
- Archived

Proposed rules:
1. Editing creates or updates a Draft version; the currently Published version remains unchanged.
2. Submit-review freezes the submitted version or records an immutable content snapshot.
3. Review validates the full block tree, referenced service/material/equipment/project/media records, locale and links.
4. Approval applies to that exact page version and locale.
5. Publishing rechecks the approved version, permissions, references and all media publication states.
6. Any content mutation after approval creates a new Draft and cannot inherit the prior approval.
7. Restoring an older version creates a new Draft; it never auto-publishes.
8. Translation API output is a Draft and cannot bypass human review.

The owner-approved policy must decide whether reviewer and publisher may be the same person. Until then, the API must enforce the explicit permissions and fail closed.

## 6. Preview and rendering safety

- Desktop, tablet and mobile previews use the same validated page-version data as public rendering, with bounded viewport presets.
- Preview must be authenticated and must not expose Draft content to anonymous users.
- Preview links must not become permanent public URLs or bypass session checks.
- Preview mode must not execute arbitrary content, external scripts or third-party embeds.
- Rendering must tolerate missing/deleted references safely: show a controlled placeholder in preview and block publication when a required reference is invalid.
- Public pages must not render Draft, Pending Review, Approved-but-unpublished or Archived versions.
- Server-side output must escape text and use safe URL/image components; do not concatenate untrusted content into HTML or CSS.

## 7. Contract and test requirements

Proposed contract tests:
- Reject an unknown block `type`.
- Reject unknown properties for each known block.
- Reject missing required fields and invalid enum values.
- Reject oversized text/list payloads once numeric limits are approved.
- Reject raw HTML, script-like payloads and unsafe URL schemes.
- Reject media references outside the user's scope or not eligible for public use.
- Reject references to unpublished/inactive service or equipment records.
- Ensure public API returns only Published page versions and supported block types.
- Ensure Draft preview requires an authorized session.
- Ensure edits after approval invalidate prior approval.
- Ensure restore creates Draft, not Published.
- Ensure translation output stays Draft until approved.
- Ensure AI accounts cannot approve, publish, change roles or critical settings.

Runtime tests must validate both response and persisted state using synthetic data and isolated infrastructure. Static schema tests alone do not prove renderer safety.

## 8. Decisions still required

| Decision | Status |
|---|---|
| Final block catalogue and field names | OPEN — owner/product review |
| Text formatting grammar (plain text vs restricted rich text) | OPEN |
| Numeric text/list/image limits | OPEN |
| Design tokens and responsive presets | OPEN — final design deferred |
| Whether external links are allowed and exact policy | OPEN |
| Media selection UX and asset eligibility rules | OPEN |
| Reviewer/publisher separation policy | OPEN |
| Locale fallback and missing-translation behavior | OPEN |
| Preview authentication and expiry mechanism | OPEN |
| CMS framework/editor implementation | OPEN — depends on stack |

Do not treat this proposal as approval to implement arbitrary page-builder features or as a final design specification.

## 9. Release gate

CMS implementation must remain blocked until:
1. The block catalogue and field constraints are approved.
2. JSON/OpenAPI schemas are finite and versioned.
3. Server-side validation is applied on every write/import/restore/publish path.
4. Renderer uses a closed component registry and safe output encoding.
5. Draft preview is private and authenticated.
6. Page version, locale and approval transitions are immutable/auditable.
7. Runtime tests cover invalid payloads, permission denials, media references and publication transitions.

**Conclusion:** the Master Spec's CMS capabilities are translated into a finite candidate model, but the catalogue is still PROPOSED and not an implementation-ready or owner-approved schema.
