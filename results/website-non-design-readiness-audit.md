# Website non-design readiness audit

**Baseline:** `design/full-redesign-v2` at `3f6db0a50a19049504cf169de7293d94485f09c6`  
**Status:** implementation is a local-first frontend preview; not production-ready.  
**Scope:** functionality, content integrity, accessibility, localization, SEO foundations, security, testing, and backend readiness. Visual redesign and final brand design are explicitly out of scope.

## 1. Verified current state

- Next.js 15.5.9, React 19.1.1, TypeScript strict mode.
- Localized routes exist for RU, ET, EN.
- Six service detail routes exist in all three locales (18 routes).
- The home page contains services, materials, company information, portfolio, equipment, FAQ, and contact sections.
- Portfolio images and several other photos are temporary stock images. Portfolio cards explicitly label them as demo images and state that they are not Aspectehitus projects.
- The inquiry form is deliberately non-functional: its submit button is disabled and the page explains that secure submission will be connected later.
- There is no confirmed production domain, hosting provider, database deployment, mail provider, or production secrets configuration in this website package.
- The current website package contains no CMS, authentication, inquiry API, database adapter, upload pipeline, or admin interface.
- Existing route smoke tests cover 3 locales, 18 service routes, and two not-found routes. They do not test form submission, accessibility, privacy, SEO metadata, image availability, or real backend behavior.
- GitHub Actions build and route smoke validation passed for the V2 baseline. This proves static build and route responses only; it does not prove backend functionality or production readiness.

## 2. Functional gaps

| Area | Current state | Required completion |
|---|---|---|
| Inquiry form | UI only; submit disabled | Server validation, persistence, unique ID, timestamp, admin visibility, email notification, abuse protection |
| Attachments | Not implemented | Private quarantine, type/size checks, malware scanning, authorization, retention policy |
| Materials | Static explanatory section | CMS-backed catalogue, filters/search, material detail, comparison up to four, request association; no public material prices |
| Portfolio | Demo-only cards | Internal archive, object/uploader relation, rights review, client consent where required, owner/authorized-manager approval, approved-only publication |
| Equipment | Static list | CMS-backed public catalogue; internal object assignment remains private to authorized roles |
| News/articles | No section or route in current V2 home implementation | CMS-backed localized articles and publication workflow |
| FAQ | Static content | CMS management; Telegram integration is a later phase |
| CMS/admin | Not implemented | Russian-language admin, role-based access, audit log, review/publish workflow |
| Contact channels | Contact copy only | Confirmed company contact details and approved contact links |
| Localization | Static RU/ET/EN dictionaries | Server-side translation workflow, review/approval before publication, metadata and fallback policy |
| SEO | Per-page title/description only | Confirmed canonical domain, sitemap, robots policy, alternates, social metadata, structured data based only on verified company facts |

## 3. Non-design issues to address

1. **Production domain is unknown.** Do not invent canonical URLs, sitemap hostnames, company email addresses, or social profiles.
2. **Technology and infrastructure decisions remain open.** Backend/database/auth/session/upload/mail stack and production hosting must be chosen before implementing production integrations.
3. **The root HTML language starts as Russian and is corrected client-side from the URL.** This should be made correct in the server-rendered document before SEO/accessibility sign-off.
4. **The homepage footer links to `#top`, but the current V2 page does not define a matching top anchor.**
5. **The homepage navigation is localized, but the service detail navigation has no explicit accessible navigation label.**
6. **Current smoke tests are route-only.** Add assertions for document language, page titles/descriptions, key localized copy, form disabled-state messaging, demo-photo notices, internal links, and missing routes.
7. **Image usage must be rechecked before production.** Retain image credits and verify source/license/availability; replace all temporary images with approved company photos before publication.
8. **Company claims must remain conservative.** Do not add guarantees, certifications, project counts, staff numbers, client logos, or equipment specifications unless confirmed by the owner.

## 4. Recommended implementation sequence

### P0 — Foundation and decisions
- Confirm the application stack and production hosting.
- Confirm the production domain and contact details.
- Select database, session/authentication approach, file storage/scanning, and email delivery provider.
- Define development, staging, and production configuration; keep secrets out of Git.
- Confirm privacy notice, consent wording, retention/deletion rules, and responsible publication approvers.

### P1 — Public website completion
- Correct server-rendered locale language and metadata behavior.
- Add a working, tested navigation and footer anchor structure.
- Add metadata and SEO foundations once the canonical domain is confirmed.
- Expand automated tests beyond route smoke checks.
- Complete accessible form labels, autocomplete hints, keyboard/focus behavior, error and success states.
- Keep form submission disabled until a real secure backend is available; never simulate successful submission.

### P2 — Inquiry backend
- Implement server-side validation and rate limiting.
- Persist inquiries with unique identifiers and timestamps.
- Keep email optional; require the confirmed mandatory fields from the master specification.
- Send notifications through the selected provider.
- Add secure attachment quarantine and scanning only after storage and scanning providers are selected.
- Add admin inquiry list/detail/status workflow with permission checks and audit events.

### P3 — CMS and publication
- Build localized page/content management.
- Implement Draft → Pending Review → Approved → Published → Archived workflow.
- Implement media rights review and owner/authorized-manager approval.
- Keep internal media and private object data out of public responses.
- Add materials, equipment, FAQ, news, and portfolio management.

### P4 — Release readiness
- Run accessibility, localization, security, privacy, responsive, performance, and restore tests.
- Replace temporary stock imagery with approved company imagery.
- Verify all company facts, contacts, policies, and legal text with the owner.
- Deploy to staging first; production deployment requires explicit owner approval.

## 5. Acceptance gates

The website is not ready for public production until all of the following are true:

- A real inquiry can be submitted and persisted, with optional email handled correctly.
- Admin access and every privileged operation are protected by server-side authorization.
- Uploads are private by default and cannot be published without review and approval.
- Public APIs/pages expose only approved public content and no private object/client data.
- RU/ET/EN pages render correct server-side language and reviewed translations.
- Automated tests cover the public routes and critical form, authorization, privacy, and publication contracts.
- Domain, contact details, privacy information, image rights, and company claims are verified.
- Staging checks and backup restoration checks pass.
- The owner explicitly approves production release.

## 6. Out of scope for this pass

- Final visual design, logo, and art direction (deferred to a dedicated local AI design workflow).
- Production deployment or public exposure of local development services.
- Bank integration, client cabinet, mobile apps, GPS, full CRM, automatic pricing calculator, and Telegram bot.
- Merging preview/design branches into `main` without explicit approval.

---
This document records a readiness audit and implementation sequence. It is not evidence that the listed backend, CMS, security, or operational controls have already been implemented.
