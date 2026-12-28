# Aspectehitus OÜ — local-first website

The website is developed and tested on the iMac first. No public hosting is configured.

## Requirements
- Node.js 22 LTS (download the macOS x64 installer for the Intel iMac)
- npm, included with Node.js

## Run locally
In iTerm2 tab ASPECTEHITUS:

```bash
cd ~/AI/aspectehitus-agents
git fetch origin
git switch -c site/local-first-v1 --track origin/site/local-first-v1  # если локальной ветки ещё нет\n# Если ветка уже существует: git switch site/local-first-v1\ngit pull --ff-only
cd website
npm install
npm run dev
```

Open http://127.0.0.1:3000/ru

Languages: /ru, /et, /en.

## Current scope
Responsive multilingual homepage, service overview, company section, portfolio placeholder, equipment overview and inquiry form interface. The inquiry form is not yet connected to a backend. Hosting and deployment are intentionally deferred until local development and testing are complete.

Do not invent company history, certifications, guarantees, metrics or testimonials. Publish only approved photos. Keep secrets out of source control.
