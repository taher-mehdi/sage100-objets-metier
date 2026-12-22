/**
 * MDX compilation at build time: GitHub-flavoured Markdown, heading anchors and
 * Shiki syntax highlighting (no highlighting JavaScript is shipped to the browser).
 */
import { serialize } from "next-mdx-remote/serialize";
import type { MDXRemoteSerializeResult } from "next-mdx-remote";
import remarkGfm from "remark-gfm";
import rehypeSlug from "rehype-slug";
import rehypeShikiFromHighlighter from "@shikijs/rehype/core";
import { createHighlighter, type Highlighter, type ShikiTransformer } from "shiki";

let highlighterPromise: Promise<Highlighter> | null = null;

export const CODE_THEME = "github-light-high-contrast";
const LANGUAGES = ["python", "bat", "bash", "text", "json", "toml", "yaml", "typescript", "tsx"];

export function getHighlighter(): Promise<Highlighter> {
  highlighterPromise ??= createHighlighter({ themes: [CODE_THEME], langs: LANGUAGES });
  return highlighterPromise;
}

/**
 * Exposes code-fence metadata to the CodeBlock component as data attributes:
 * `title="…"` becomes a caption and `context="cpta|cial"` a note explaining the
 * fragment runs inside an open connection. Verification-only flags (`norun`,
 * `raises`) are not rendered.
 */
const metaTransformer: ShikiTransformer = {
  name: "pysage100-meta",
  pre(node) {
    const raw = (this.options.meta as { __raw?: string } | undefined)?.__raw ?? "";
    node.properties["data-language"] = this.options.lang;
    const title = /title="([^"]*)"/.exec(raw)?.[1];
    const context = /context="([^"]*)"/.exec(raw)?.[1];
    if (title) node.properties["data-title"] = title;
    if (context) node.properties["data-context"] = context;
  },
};

export async function compileMdx(source: string): Promise<MDXRemoteSerializeResult> {
  const highlighter = await getHighlighter();
  return serialize(source, {
    parseFrontmatter: false,
    mdxOptions: {
      format: "mdx",
      remarkPlugins: [remarkGfm],
      rehypePlugins: [
        rehypeSlug,
        [
          rehypeShikiFromHighlighter,
          highlighter,
          { theme: CODE_THEME, defaultLanguage: "text", fallbackLanguage: "text", transformers: [metaTransformer] },
        ],
      ],
    },
  });
}

/** Highlight a standalone code string (examples page, API reference). */
export async function highlight(code: string, lang: string): Promise<string> {
  const highlighter = await getHighlighter();
  return highlighter.codeToHtml(code, { lang, theme: CODE_THEME });
}
