import type { GetStaticProps } from "next";
import Link from "next/link";
import { Layout } from "@/components/layout/Layout";
import { HighlightedCode } from "@/components/mdx/CodeBlock";
import { Callout } from "@/components/mdx/Callout";
import { site } from "@/config/site";
import examplesJson from "@/generated/examples.json";
import { highlight } from "@/lib/mdx";

interface Example {
  path: string;
  slug: string;
  title: string;
  description: string;
  code: string;
  html: string;
}

export default function ExamplesPage({ examples }: { examples: Example[] }) {
  return (
    <Layout
      seo={{
        title: "Examples",
        description: "Runnable example scripts shipped with the sage100 library: connections, customers, stock and installation discovery.",
        path: "/examples",
      }}
    >
      <div className="container page-section narrow">
        <header className="page-header">
          <h1>Examples</h1>
          <p className="page-header__lead">
            The scripts in the library&apos;s <code>examples/</code> folder, shown unchanged. They read their
            configuration from environment variables so no password is written in code.
          </p>
        </header>
        <Callout type="note" title="Before you run them">
          <p>
            You need Windows, a 32-bit CPython 3.11 or newer, pywin32 and a licensed Sage 100 installation with Objets
            Métiers registered. Start with <Link href="/docs/installation">Installation</Link> and run{" "}
            <code>python -m sage100 doctor</code> first.
          </p>
        </Callout>
        <nav aria-label="Examples on this page" className="example-index">
          <ul>
            {examples.map((e) => (
              <li key={e.slug}>
                <a href={`#${e.slug}`}>{e.title}</a>
              </li>
            ))}
          </ul>
        </nav>
        {examples.map((e) => (
          <section key={e.slug} className="example" aria-labelledby={e.slug}>
            <h2 id={e.slug}>{e.title}</h2>
            <p className="example__path">
              <a href={`${site.github.url}/blob/main/${e.path}`} target="_blank" rel="noopener noreferrer">
                <code>{e.path}</code>
              </a>
            </p>
            <HighlightedCode html={e.html} code={e.code} label="Python" title={e.path.split("/").pop()} />
          </section>
        ))}
      </div>
    </Layout>
  );
}

const ORDER = ["discover_installation", "connect", "connect_commercial", "accounting-list_customers", "commercial-article_stock"];

export const getStaticProps: GetStaticProps = async () => {
  const sorted = [...(examplesJson as Omit<Example, "html">[])].sort(
    (a, b) => (ORDER.indexOf(a.slug) + 1 || 99) - (ORDER.indexOf(b.slug) + 1 || 99),
  );
  const examples = await Promise.all(sorted.map(async (e) => ({ ...e, html: await highlight(e.code, "python") })));
  return { props: { examples } };
};
