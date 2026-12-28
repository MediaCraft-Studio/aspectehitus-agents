import { spawn } from "node:child_process";

const host = "127.0.0.1";
const port = 3100;
const base = `http://${host}:${port}`;
const locales = ["ru", "et", "en"];
const services = [
  "paving",
  "kerbs",
  "asphalt",
  "base-preparation",
  "landscaping",
  "winter-maintenance",
];

const server = spawn(
  process.execPath,
  ["node_modules/next/dist/bin/next", "start", "--hostname", host, "--port", String(port)],
  { stdio: ["ignore", "pipe", "pipe"] },
);

let serverOutput = "";
server.stdout.on("data", chunk => { serverOutput += chunk.toString(); });
server.stderr.on("data", chunk => { serverOutput += chunk.toString(); });

async function waitForServer() {
  const deadline = Date.now() + 30_000;
  while (Date.now() < deadline) {
    if (server.exitCode !== null) {
      throw new Error(`Next.js server exited early.\\n${serverOutput}`);
    }
    try {
      const response = await fetch(base);
      if (response.status < 500) return;
    } catch {
      await new Promise(resolve => setTimeout(resolve, 300));
    }
  }
  throw new Error(`Next.js server did not become ready.\\n${serverOutput}`);
}

async function expectStatus(path, expected, expectedLang) {
  const response = await fetch(`${base}${path}`);
  if (response.status !== expected) {
    throw new Error(`${path}: expected HTTP ${expected}, received ${response.status}`);
  }
  const body = await response.text();
  if (expected === 200 && body.length < 500) {
    throw new Error(`${path}: response body is unexpectedly short`);
  }
  if (expected === 200 && expectedLang) {
    const htmlTag = body.match(/<html\\b[^>]*>/i)?.[0] ?? "";
    const actualLang = htmlTag.match(/\\blang="([^"]+)"/i)?.[1];
    if (actualLang !== expectedLang) {
      throw new Error(`${path}: expected server-rendered html lang="${expectedLang}", received "${actualLang ?? "missing"}"`);
    }
  }
  console.log(`HTTP ${response.status} ${path}`);
}

try {
  await waitForServer();
  for (const locale of locales) {
    await expectStatus(`/${locale}`, 200, locale);
    for (const service of services) {
      await expectStatus(`/${locale}/services/${service}`, 200, locale);
    }
  }
  await expectStatus("/ru/services/not-a-real-service", 404);
  await expectStatus("/xx", 404);
  console.log("Smoke test passed: 3 locales, 18 service pages, 20 server-rendered language checks, and 2 not-found routes.");
} finally {
  server.kill("SIGTERM");
}
