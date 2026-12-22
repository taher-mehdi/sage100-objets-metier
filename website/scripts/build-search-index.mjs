/**
 * Pre-build step (runs automatically before `next build`, or with `npm run search-index`):
 *
 *   public/search-index.json   documents for the client-side MiniSearch index
 *   public/sitemap.xml         every static route, with NEXT_PUBLIC_SITE_URL as origin
 *   public/robots.txt          allows everything and points to the sitemap
 *   public/fonts/carbon-icons-webfont.{woff,woff2}   Carbon's icon font, copied from node_modules
 *
 * Generated files are git-ignored.
 */
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import matter from "gray-matter";
import GithubSlugger from "github-slugger";
import nextEnv from "@next/env";

const root = process.cwd();
nextEnv.loadEnvConfig(root);

const require = createRequire(import.meta.url);
const CONTENT = path.join(root, "content");
const PUBLIC = path.join(root, "public");
const siteUrl = (process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000").replace(/\/+$/, "");

const readJson = (file) => JSON.parse(fs.readFileSync(file, "utf8"));

/** Markdown → plain text good enough for search (code kept, syntax removed). */
function toText(markdown) {
  return markdown
    .replace(/^```.*$/gm, "")
    .replace(/<[A-Z][^>]*\/>/g, "")
    .replace(/<\/?[A-Za-z][^>]*>/g, "")
    .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/`([^`]*)`/g, "$1")
    .replace(/[*_]{1,2}([^*_\n]+)[*_]{1,2}/g, "$1")
    .replace(/^\s*[|>#-]+\s?/gm, " ")
    .replace(/\|/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

const plainHeading = (h) =>
  h
    .replace(/`([^`]*)`/g, "$1")
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/[*_]{1,2}([^*_]+)[*_]{1,2}/g, "$1")
    .trim();

/** Split an MDX body into sections at `##` headings (outside code fences). */
function sections(body) {
  const slugger = new GithubSlugger();
  const out = [{ heading: "", anchor: "", lines: [] }];
  let fence = false;
  for (const line of body.split(/\r?\n/)) {
    if (/^\s*```/.test(line)) fence = !fence;
    const m = !fence && /^(#{2,3})\s+(.+?)\s*#*\s*$/.exec(line);
    if (m) {
      const text = plainHeading(m[2]);
      const anchor = slugger.slug(text);
      if (m[1].length === 2) {
        out.push({ heading: text, anchor, lines: [] });
        continue;
      }
    }
    out[out.length - 1].lines.push(line);
  }
  return out.filter((s) => s.heading || s.lines.join("").trim());
}

const docs = [];
let id = 0;
const add = (doc) => {
  const text = doc.text.length > 4000 ? `${doc.text.slice(0, 4000)}…` : doc.text;
  docs.push({ id: id++, ...doc, text, excerpt: doc.excerpt ?? text.slice(0, 180) });
};
const routes = new Set(["/", "/docs", "/reference", "/examples", "/tutorials", "/compatibility", "/faq", "/community"]);

function indexMdxPage(file, href, section) {
  const { data, content } = matter(fs.readFileSync(file, "utf8"));
  routes.add(href);
  for (const s of sections(content)) {
    const text = toText(s.lines.join("\n"));
    add({
      title: data.title,
      heading: s.heading,
      href: s.anchor ? `${href}#${s.anchor}` : href,
      section,
      text: s.heading ? text : `${data.description} ${text}`,
      excerpt: s.heading ? undefined : data.description,
    });
  }
  return data;
}

// ------------------------------------------------------------ docs
for (const version of readJson(path.join(CONTENT, "docs", "versions.json"))) {
  const base = version.latest ? "/docs" : `/docs/${version.id}`;
  const nav = readJson(path.join(CONTENT, "docs", version.id, "_nav.json"));
  for (const sec of nav) {
    for (const slug of sec.items) {
      const href = slug === "index" ? base : `${base}/${slug}`;
      indexMdxPage(path.join(CONTENT, "docs", version.id, `${slug}.mdx`), href, version.latest ? "Docs" : `Docs ${version.label}`);
    }
  }
}

// ------------------------------------------------------- tutorials
for (const file of fs.readdirSync(path.join(CONTENT, "tutorials")).filter((f) => f.endsWith(".mdx"))) {
  indexMdxPage(path.join(CONTENT, "tutorials", file), `/tutorials/${file.replace(/\.mdx$/, "")}`, "Tutorial");
}

// --------------------------------------------------- compatibility
indexMdxPage(path.join(CONTENT, "pages", "compatibility.mdx"), "/compatibility", "Compatibility");

// ------------------------------------------------------------- FAQ
{
  const { data } = matter(fs.readFileSync(path.join(CONTENT, "pages", "faq.mdx"), "utf8"));
  for (const item of data.items ?? []) {
    add({ title: item.question, heading: item.group, href: "/faq", section: "FAQ", text: toText(item.answer) });
  }
}

// ------------------------------------------------------- API reference
{
  const api = readJson(path.join(root, "src", "generated", "api.json"));
  const groups = readJson(path.join(root, "src", "config", "reference-groups.json"));
  const docText = (d) => [d.summary, ...d.body.filter((b) => b.type === "p").map((b) => b.text)].join(" ");
  for (const g of groups) {
    const href = `/reference/${g.slug}`;
    routes.add(href);
    add({ title: g.title, heading: "", href, section: "API", text: g.description, excerpt: g.description });
    for (const moduleName of g.modules) {
      const mod = api.modules.find((m) => m.name === moduleName);
      if (!mod) continue;
      for (const c of mod.classes.filter((x) => !x.name.startsWith("_"))) {
        const members = [
          ...c.fields.map((f) => `${f.name} ${f.sageName} ${f.doc}`),
          ...c.methods.filter((m) => !m.name.startsWith("_")).map((m) => `${m.name} ${m.doc.summary}`),
          ...c.properties.map((p) => `${p.name} ${p.doc.summary}`),
          ...c.enumMembers.map((e) => e.name),
        ].join(" ");
        add({
          title: c.name,
          heading: `${moduleName}${c.sageInterface ? ` · ${c.sageInterface}` : ""}`,
          href: `${href}#${c.name}`,
          section: "API",
          text: toText(`${docText(c.doc)} ${members}`),
          excerpt: toText(c.doc.summary),
        });
      }
      for (const f of mod.functions.filter((x) => !x.name.startsWith("_"))) {
        add({ title: `${f.name}()`, heading: moduleName, href: `${href}#${f.name}`, section: "API", text: toText(docText(f.doc)), excerpt: toText(f.doc.summary) });
      }
    }
  }
  for (const c of api.cli.commands) {
    add({ title: `${api.cli.program} ${c.name}`, heading: "Command line", href: `/reference/cli#cli-${c.name}`, section: "API", text: `${c.help} ${c.options.map((o) => `${o.flag} ${o.help}`).join(" ")}` });
  }
}

// ------------------------------------------------------------ examples
for (const e of readJson(path.join(root, "src", "generated", "examples.json"))) {
  add({ title: e.title, heading: e.path, href: `/examples#${e.slug}`, section: "Example", text: toText(`${e.description} ${e.code}`), excerpt: e.path });
}

// ------------------------------------------------------- community page
add({
  title: "Community",
  heading: "",
  href: "/community",
  section: "Community",
  text: "Ask a question, report a bug, request a feature, share an integration, compatibility report, contribute, forum, Discourse, GitHub Discussions, guidelines, code of conduct",
  excerpt: "Ask questions, report bugs, request features, share integrations and contribute.",
});

fs.mkdirSync(PUBLIC, { recursive: true });
fs.writeFileSync(path.join(PUBLIC, "search-index.json"), JSON.stringify(docs));

// -------------------------------------------------- sitemap & robots
const today = new Date().toISOString().slice(0, 10);
const urls = [...routes]
  .sort()
  .map((r) => `  <url><loc>${siteUrl}${r === "/" ? "/" : r}</loc><lastmod>${today}</lastmod></url>`)
  .join("\n");
fs.writeFileSync(
  path.join(PUBLIC, "sitemap.xml"),
  `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`,
);
fs.writeFileSync(path.join(PUBLIC, "robots.txt"), `User-agent: *\nAllow: /\n\nSitemap: ${siteUrl}/sitemap.xml\n`);

// ------------------------------------------------------ Carbon icon font
const fontDir = path.dirname(require.resolve("carbon-react/lib/style/assets/carbon-icons-webfont.woff2"));
fs.mkdirSync(path.join(PUBLIC, "fonts"), { recursive: true });
for (const ext of ["woff", "woff2"]) {
  fs.copyFileSync(path.join(fontDir, `carbon-icons-webfont.${ext}`), path.join(PUBLIC, "fonts", `carbon-icons-webfont.${ext}`));
}

console.log(`search-index.json: ${docs.length} documents · sitemap.xml: ${routes.size} URLs (${siteUrl}) · icon fonts copied`);
