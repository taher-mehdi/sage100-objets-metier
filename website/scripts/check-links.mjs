/**
 * Checks every internal link and in-page anchor of the static export in `out/`.
 * Run after `npm run build`: `npm run check-links`. Add `--external` to also
 * list external URLs (they are not fetched, to keep the check offline).
 * Exits with code 1 if any internal link or anchor is broken.
 */
import fs from "node:fs";
import path from "node:path";

const OUT = path.join(process.cwd(), "out");
if (!fs.existsSync(OUT)) {
  console.error("out/ not found: run `npm run build` first.");
  process.exit(2);
}

const walk = (dir) =>
  fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const p = path.join(dir, e.name);
    return e.isDirectory() ? walk(p) : [p];
  });

const htmlFiles = walk(OUT).filter((f) => f.endsWith(".html"));
const decode = (s) => s.replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">");

/** URL path → exported file. */
function resolveFile(urlPath) {
  const clean = decodeURIComponent(urlPath.replace(/\/+$/, "")) || "/";
  const candidates =
    clean === "/" ? ["index.html"] : [`${clean}.html`, `${clean}/index.html`, clean].map((c) => c.replace(/^\//, ""));
  for (const c of candidates) {
    const f = path.join(OUT, c);
    if (fs.existsSync(f) && fs.statSync(f).isFile()) return f;
  }
  return null;
}

const idCache = new Map();
function idsOf(file) {
  if (!idCache.has(file)) {
    const html = fs.readFileSync(file, "utf8");
    idCache.set(file, new Set([...html.matchAll(/\sid="([^"]+)"/g)].map((m) => decode(m[1]))));
  }
  return idCache.get(file);
}

const problems = [];
const external = new Set();
let checked = 0;

for (const file of htmlFiles) {
  const page = "/" + path.relative(OUT, file).split(path.sep).join("/").replace(/(index)?\.html$/, "");
  const html = fs.readFileSync(file, "utf8");
  for (const m of html.matchAll(/<a\s[^>]*href="([^"]*)"/g)) {
    const href = decode(m[1]);
    if (/^(mailto:|tel:|javascript:)/.test(href)) continue;
    if (/^https?:\/\//.test(href)) {
      external.add(href);
      continue;
    }
    checked++;
    const [p, hash] = href.split("#");
    const target = p ? resolveFile(p.split("?")[0]) : file;
    if (!target) {
      problems.push(`${page}: broken link ${href}`);
      continue;
    }
    if (hash && !idsOf(target).has(decodeURIComponent(hash))) problems.push(`${page}: missing anchor ${href}`);
  }
}

console.log(`${htmlFiles.length} pages, ${checked} internal links checked, ${external.size} distinct external URLs`);
if (process.argv.includes("--external")) [...external].sort().forEach((u) => console.log(`  external: ${u}`));
if (problems.length) {
  console.error(`\n${problems.length} problem(s):`);
  [...new Set(problems)].forEach((p) => console.error(`  ${p}`));
  process.exit(1);
}
console.log("No broken internal links or anchors.");
