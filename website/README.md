# Aspectehitus OÜ — local-first website

The website is developed and tested on the iMac first. No public hosting is configured.

## Requirements
- Node.js 22 LTS (Intel macOS x64)
- npm, included with Node.js

## Run locally
In iTerm2 tab ASPECTEHITUS:

```bash
cd ~/AI/aspectehitus-agents
git fetch origin
git switch site/local-first-v1
git pull --ff-only origin site/local-first-v1
cd website
npm install
npm run dev
```

Open http://127.0.0.1:3000/ru

Languages: /ru, /et, /en.

## Current scope
- Multilingual responsive homepage and service overview.
- Separate localized detail pages for paving, kerbs, asphalt, base preparation, landscaping and winter maintenance.
- Materials introduction without public prices.
- Company, equipment, portfolio preview and inquiry form interface.
- The inquiry form is not yet connected to a backend.
- Real project photos are not included yet; portfolio publication must wait for verified rights and approval.
- GitHub Actions builds the website on pushes to this branch and on pull requests.

Hosting and deployment are intentionally deferred until local development and testing are complete.

Do not invent company history, certifications, guarantees, metrics or testimonials. Publish only approved photos. Keep secrets out of source control.
