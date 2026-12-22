/**
 * Site-wide configuration. Every external URL is derived from public
 * environment variables (see `.env.example`) so the site can be pointed at a
 * fork, a renamed repository or a future Discourse forum without code changes.
 */
// Small metadata file (not api.json) so every page bundle stays light.
import api from "@/generated/meta.json";

const trimSlash = (value: string) => value.replace(/\/+$/, "");

const repo = process.env.NEXT_PUBLIC_GITHUB_REPO || "taher-mehdi/sage100-objets-metier";
const githubUrl = `https://github.com/${repo}`;
const forumUrl = trimSlash(process.env.NEXT_PUBLIC_FORUM_URL || "");
const pypiUrl = trimSlash(process.env.NEXT_PUBLIC_PYPI_URL || "");
const discussionsEnabled = process.env.NEXT_PUBLIC_GITHUB_DISCUSSIONS === "true";

export const site = {
  name: "PySage100",
  tagline: "Sage 100 Business Objects, directly from Python.",
  description:
    "PySage100 (the sage100 Python package) is an open-source SDK for Sage 100 (France) Objets Métiers: typed, read-only access to accounting and commercial data from Python on Windows.",
  url: trimSlash(process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000"),
  organisation: "n1erp",
  /** Import name of the Python package. */
  packageName: api.package,
  /** Distribution name declared by the project (not yet published on PyPI). */
  distributionName: api.distribution,
  libraryVersion: api.version,
  license: "MIT",
  github: {
    repo,
    url: githubUrl,
    issues: `${githubUrl}/issues`,
    newBug: `${githubUrl}/issues/new?template=bug_report.yml`,
    newFeature: `${githubUrl}/issues/new?template=feature_request.yml`,
    newDocs: `${githubUrl}/issues/new?template=documentation.yml`,
    newCompatibility: `${githubUrl}/issues/new?template=compatibility_report.yml`,
    discussionsEnabled,
    discussions: `${githubUrl}/discussions`,
    contributing: `${githubUrl}/blob/main/CONTRIBUTING.md`,
    codeOfConduct: `${githubUrl}/blob/main/CODE_OF_CONDUCT.md`,
    pulls: `${githubUrl}/pulls`,
    /** Folder of the documentation sources, for "Edit this page" links. */
    editBase: `${githubUrl}/edit/main/website/`,
  },
  forum: {
    url: forumUrl,
    enabled: forumUrl.length > 0,
  },
  pypi: {
    url: pypiUrl,
    published: pypiUrl.length > 0,
  },
} as const;

/** Where questions should go: the forum if configured, else GitHub. */
export function questionsUrl(): string {
  if (site.forum.enabled) return site.forum.url;
  if (site.github.discussionsEnabled) return `${site.github.discussions}/new?category=q-a`;
  return `${site.github.issues}/new?labels=question`;
}

export function absoluteUrl(path: string): string {
  return `${site.url}${path.startsWith("/") ? path : `/${path}`}`;
}

export const mainNav = [
  { label: "Home", href: "/" },
  { label: "Documentation", href: "/docs" },
  { label: "API Reference", href: "/reference" },
  { label: "Examples", href: "/examples" },
  { label: "Tutorials", href: "/tutorials" },
  { label: "Compatibility", href: "/compatibility" },
  { label: "FAQ", href: "/faq" },
  { label: "Community", href: "/community" },
] as const;
