import Link from "next/link";
import { Fragment, type ReactNode } from "react";

/**
 * Renders the tiny Markdown subset used in docstrings and FAQ answers:
 * `code`, **bold**, *emphasis* and [links](/path). Everything else is text,
 * so no HTML from data is ever injected.
 */
export function InlineMarkdown({ text }: { text: string }) {
  const nodes: ReactNode[] = [];
  const pattern = /(`[^`]+`)|(\*\*[^*]+\*\*)|(\*[^*\s][^*]*\*)|(\[[^\]]+\]\([^)\s]+\))/g;
  let last = 0;
  let match: RegExpExecArray | null;
  let key = 0;
  while ((match = pattern.exec(text))) {
    if (match.index > last) nodes.push(text.slice(last, match.index));
    const token = match[0];
    if (token.startsWith("`")) nodes.push(<code key={key++}>{token.slice(1, -1)}</code>);
    else if (token.startsWith("**")) nodes.push(<strong key={key++}>{token.slice(2, -2)}</strong>);
    else if (token.startsWith("*")) nodes.push(<em key={key++}>{token.slice(1, -1)}</em>);
    else {
      const m = /^\[([^\]]+)\]\(([^)\s]+)\)$/.exec(token);
      const label = m?.[1] ?? token;
      const href = m?.[2] ?? "#";
      nodes.push(
        href.startsWith("/") ? (
          <Link key={key++} href={href} data-next-link="true">
            {label}
          </Link>
        ) : (
          <a key={key++} href={href} target="_blank" rel="noopener noreferrer">
            {label}
          </a>
        ),
      );
    }
    last = match.index + token.length;
  }
  if (last < text.length) nodes.push(text.slice(last));
  return <>{nodes.map((n, i) => (typeof n === "string" ? <Fragment key={`t${i}`}>{n}</Fragment> : n))}</>;
}
