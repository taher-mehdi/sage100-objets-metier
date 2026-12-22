import { useRef, type ComponentPropsWithoutRef } from "react";
import { CopyButton } from "./CopyButton";

const LANGUAGE_LABELS: Record<string, string> = {
  python: "Python",
  bat: "Windows cmd",
  bash: "Shell",
  text: "Output",
  json: "JSON",
  toml: "TOML",
  yaml: "YAML",
  typescript: "TypeScript",
};

const CONTEXT_NOTES: Record<string, { code: string; text: string }> = {
  cpta: { code: "cpta", text: "an open accounting connection" },
  cial: { code: "cial", text: "an open commercial connection" },
};

type PreProps = ComponentPropsWithoutRef<"pre"> & {
  "data-language"?: string;
  "data-title"?: string;
  "data-context"?: string;
};

/** Replaces <pre> in MDX: language label, optional title and context note, copy button. */
export function CodeBlock(props: PreProps) {
  const { "data-language": lang = "text", "data-title": title, "data-context": context, children, ...rest } = props;
  const ref = useRef<HTMLPreElement>(null);
  const note = context ? CONTEXT_NOTES[context] : undefined;
  return (
    <div className="code-block">
      <div className="code-block__bar">
        <span className="code-block__lang">{LANGUAGE_LABELS[lang] ?? lang}</span>
        {title && <span className="code-block__title">{title}</span>}
        {note && (
          <span className="code-block__context">
            <code>{note.code}</code> is {note.text}
          </span>
        )}
        <span className="code-block__copy">
          <CopyButton getText={() => ref.current?.innerText.replace(/\n$/, "") ?? ""} />
        </span>
      </div>
      {/* tabIndex makes horizontally scrollable code reachable by keyboard */}
      <pre ref={ref} {...rest} tabIndex={0}>
        {children}
      </pre>
    </div>
  );
}

/** A highlighted snippet rendered from pre-built Shiki HTML (examples, reference). */
export function HighlightedCode({ html, code, label, title }: { html: string; code: string; label: string; title?: string }) {
  return (
    <div className="code-block code-sample">
      <div className="code-block__bar">
        <span className="code-block__lang">{label}</span>
        {title && <span className="code-block__title">{title}</span>}
        <span className="code-block__copy">
          <CopyButton getText={() => code} />
        </span>
      </div>
      <div dangerouslySetInnerHTML={{ __html: html }} />
    </div>
  );
}
