import type { GetStaticProps } from "next";
import Link from "next/link";
import { Layout } from "@/components/layout/Layout";
import { DocsShell, type ShellNavSection } from "@/components/layout/DocsShell";
import { Card, CardGrid } from "@/components/mdx/Cards";
import { Callout } from "@/components/mdx/Callout";
import { api, referenceGroups, referenceNav, stats, symbolMap, topLevelExports } from "@/lib/api";

interface Props {
  nav: ShellNavSection[];
  groups: { slug: string; title: string; description: string }[];
  exports: { name: string; href: string | null }[];
  counts: { classes: number; functions: number; fields: number; modules: number };
}

export default function ReferenceIndex({ nav, groups, exports, counts }: Props) {
  return (
    <Layout
      seo={{
        title: "API reference",
        description: `Reference for every public class, function, field and enumeration of the ${api.package} package, generated from its source.`,
        path: "/reference",
        image: "reference",
      }}
    >
      <DocsShell
        nav={nav}
        currentHref="/reference"
        crumbs={[{ title: "API reference", href: "/reference" }]}
        title="API reference"
        lead={`Every public class, function, field and enumeration of ${api.package} ${api.version}, generated from the library source.`}
        navLabel="API reference"
        versionLabel={api.version}
      >
        <p>
          This reference is produced by <code>website/scripts/extract_api.py</code>, which reads the library with
          Python&apos;s <code>ast</code> module without importing it. It covers {counts.modules} modules,{" "}
          {counts.classes} classes, {counts.functions} functions and {counts.fields} Sage field mappings. Descriptions
          are the library&apos;s own docstrings.
        </p>
        <Callout type="note" title="Read-only wrappers">
          <p>
            Fields map Sage properties for reading only. Assigning a field raises <code>SageReadOnlyError</code>. Some
            docstrings mention that Sage documents a property as writable; that describes Sage, not this library.
          </p>
        </Callout>
        <h2 id="modules">Modules</h2>
        <CardGrid>
          {groups.map((g) => (
            <Card key={g.slug} title={g.title} href={`/reference/${g.slug}`}>
              {g.description}
            </Card>
          ))}
        </CardGrid>
        <h2 id="top-level">Top-level imports</h2>
        <p>
          These names can be imported directly with <code>from {api.package} import …</code>:
        </p>
        <ul className="export-list">
          {exports.map((e) => (
            <li key={e.name}>
              {e.href ? (
                <Link href={e.href} data-next-link="true">
                  <code>{e.name}</code>
                </Link>
              ) : (
                <code>{e.name}</code>
              )}
            </li>
          ))}
        </ul>
      </DocsShell>
    </Layout>
  );
}

export const getStaticProps: GetStaticProps<Props> = async () => {
  const symbols = symbolMap();
  const s = stats();
  return {
    props: {
      nav: referenceNav(),
      groups: referenceGroups.map(({ slug, title, description }) => ({ slug, title, description })),
      exports: topLevelExports().map((name) => ({ name, href: symbols[name] ?? null })),
      counts: { ...s, modules: api.modules.length },
    },
  };
};
