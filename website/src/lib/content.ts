/**
 * Server-side content access (used only in getStaticProps / getStaticPaths).
 *
 * Content lives in `/content` as MDX, separate from application code:
 *   content/docs/versions.json          documentation versions
 *   content/docs/<version>/_nav.json    sidebar order for that version
 *   content/docs/<version>/*.mdx        documentation pages
 *   content/tutorials/*.mdx             tutorials (ordered by `order`)
 *   content/pages/*.mdx                 standalone pages (compatibility, FAQ)
 */
import fs from "node:fs";
import path from "node:path";
import matter from "gray-matter";
import GithubSlugger from "github-slugger";

const CONTENT = path.join(process.cwd(), "content");

export interface DocVersion {
  id: string;
  label: string;
  libraryVersion: string;
  status: string;
  latest: boolean;
}

export interface NavItem {
  slug: string;
  title: string;
  description: string;
  href: string;
}

export interface NavSection {
  title: string;
  items: NavItem[];
}

export interface TocEntry {
  id: string;
  text: string;
  depth: 2 | 3;
}

export interface Frontmatter {
  title: string;
  description: string;
  [key: string]: unknown;
}

export interface LoadedPage {
  frontmatter: Frontmatter;
  body: string;
  toc: TocEntry[];
  /** Path of the source file relative to the website folder (for edit links). */
  sourcePath: string;
}

function readJson<T>(file: string): T {
  return JSON.parse(fs.readFileSync(file, "utf8")) as T;
}

function loadMdx(file: string): LoadedPage {
  const raw = fs.readFileSync(file, "utf8");
  const { data, content } = matter(raw);
  if (typeof data.title !== "string" || typeof data.description !== "string") {
    throw new Error(`${file}: frontmatter must define "title" and "description"`);
  }
  return {
    frontmatter: data as Frontmatter,
    body: content,
    toc: extractToc(content),
    sourcePath: path.relative(process.cwd(), file).split(path.sep).join("/"),
  };
}

/** Headings `##` and `###` outside code fences, slugged like rehype-slug. */
export function extractToc(markdown: string): TocEntry[] {
  const slugger = new GithubSlugger();
  const toc: TocEntry[] = [];
  let inFence = false;
  for (const line of markdown.split(/\r?\n/)) {
    if (/^\s*```/.test(line)) {
      inFence = !inFence;
      continue;
    }
    if (inFence) continue;
    const m = /^(#{2,3})\s+(.+?)\s*#*\s*$/.exec(line);
    if (!m) continue;
    const text = plainText(m[2] ?? "");
    toc.push({ id: slugger.slug(text), text, depth: (m[1]?.length ?? 2) as 2 | 3 });
  }
  return toc;
}

/** Markdown inline syntax → plain text (what rehype-slug sees). */
export function plainText(markdown: string): string {
  return markdown
    .replace(/`([^`]*)`/g, "$1")
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/<[^>]+>/g, "")
    .replace(/[*_]{1,2}([^*_]+)[*_]{1,2}/g, "$1")
    .trim();
}

// ------------------------------------------------------------------ docs
export function getVersions(): DocVersion[] {
  return readJson<DocVersion[]>(path.join(CONTENT, "docs", "versions.json"));
}

export function getLatestVersion(): DocVersion {
  const versions = getVersions();
  const latest = versions.find((v) => v.latest) ?? versions[0];
  if (!latest) throw new Error("content/docs/versions.json lists no version");
  return latest;
}

/** URL of a doc page. The latest version lives at /docs/…, others at /docs/<version>/…. */
export function docHref(version: DocVersion, slug: string): string {
  const base = version.latest ? "/docs" : `/docs/${version.id}`;
  return slug === "index" ? base : `${base}/${slug}`;
}

export function getDocNav(version: DocVersion): NavSection[] {
  const dir = path.join(CONTENT, "docs", version.id);
  const nav = readJson<{ title: string; items: string[] }[]>(path.join(dir, "_nav.json"));
  return nav.map((section) => ({
    title: section.title,
    items: section.items.map((slug) => {
      const { frontmatter } = loadMdx(path.join(dir, `${slug}.mdx`));
      return { slug, title: frontmatter.title, description: frontmatter.description, href: docHref(version, slug) };
    }),
  }));
}

export function getDocPage(version: DocVersion, slug: string): LoadedPage {
  return loadMdx(path.join(CONTENT, "docs", version.id, `${slug}.mdx`));
}

/** All (version, slug) pairs, for getStaticPaths and the sitemap. */
export function getAllDocRoutes(): { version: DocVersion; slug: string; href: string }[] {
  return getVersions().flatMap((version) =>
    getDocNav(version).flatMap((section) =>
      section.items.map((item) => ({ version, slug: item.slug, href: item.href })),
    ),
  );
}

// ------------------------------------------------------------- tutorials
export interface TutorialMeta extends NavItem {
  level: string;
  duration: string;
  order: number;
}

export function getTutorials(): TutorialMeta[] {
  const dir = path.join(CONTENT, "tutorials");
  return fs
    .readdirSync(dir)
    .filter((f) => f.endsWith(".mdx"))
    .map((file) => {
      const slug = file.replace(/\.mdx$/, "");
      const { frontmatter } = loadMdx(path.join(dir, file));
      return {
        slug,
        title: frontmatter.title,
        description: frontmatter.description,
        href: `/tutorials/${slug}`,
        level: String(frontmatter.level ?? ""),
        duration: String(frontmatter.duration ?? ""),
        order: Number(frontmatter.order ?? 99),
      };
    })
    .sort((a, b) => a.order - b.order);
}

export function getTutorial(slug: string): LoadedPage {
  return loadMdx(path.join(CONTENT, "tutorials", `${slug}.mdx`));
}

// ----------------------------------------------------------------- pages
export function getStandalonePage(name: string): LoadedPage {
  return getStandalonePageFrom("pages", name);
}

/** An MDX file from any content folder, e.g. ("home", "quickstart"). */
export function getStandalonePageFrom(folder: string, name: string): LoadedPage {
  return loadMdx(path.join(CONTENT, folder, `${name}.mdx`));
}
