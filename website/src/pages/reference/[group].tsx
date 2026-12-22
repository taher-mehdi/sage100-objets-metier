import type { GetStaticPaths, GetStaticProps } from "next";
import { Layout } from "@/components/layout/Layout";
import { DocsShell, type ShellNavSection } from "@/components/layout/DocsShell";
import { ClassView, DocstringView, FunctionView, SymbolContext } from "@/components/reference/Reference";
import { breadcrumbJsonLd } from "@/components/seo/Seo";
import { InlineMarkdown } from "@/components/mdx/InlineMarkdown";
import { api, getGroup, getModule, importPathOf, referenceGroups, referenceNav, symbolMap, type ApiModule } from "@/lib/api";
import type { TocEntry } from "@/lib/content";

interface CliCommand {
  name: string;
  help: string;
  options: { flag: string; help: string }[];
}

interface Props {
  slug: string;
  title: string;
  description: string;
  modules: ApiModule[];
  importPaths: Record<string, string>;
  symbols: Record<string, string>;
  nav: ShellNavSection[];
  toc: TocEntry[];
  cli: { program: string; commands: CliCommand[] } | null;
}

export default function ReferenceGroupPage(props: Props) {
  const href = `/reference/${props.slug}`;
  const crumbs = [
    { title: "API reference", href: "/reference" },
    { title: props.title, href },
  ];
  return (
    <Layout
      seo={{
        title: `${props.title} API reference`,
        description: props.description,
        path: href,
        image: "reference",
        jsonLd: breadcrumbJsonLd([{ name: "Home", path: "/" }, ...crumbs.map((c) => ({ name: c.title, path: c.href }))]),
      }}
    >
      <SymbolContext.Provider value={props.symbols}>
        <DocsShell
          nav={props.nav}
          currentHref={href}
          crumbs={crumbs}
          toc={props.toc}
          title={props.title}
          lead={props.description}
          navLabel="API reference"
          versionLabel={`${api.version}`}
        >
          <p className="api-generated-note">
            Generated from the docstrings and type annotations of <code>{api.package}</code> {api.version}. Every
            wrapper field is read-only.
          </p>
          {props.cli && (
            <section className="api-module">
              <h2 id="cli">Command line</h2>
              {props.cli.commands.map((c) => (
                <section className="api-symbol" key={c.name} aria-labelledby={`cli-${c.name}`}>
                  <h3 id={`cli-${c.name}`} className="api-symbol__title">
                    <span className="api-symbol__kind">command</span> {c.name}
                  </h3>
                  <p className="api-signature api-signature--block">
                    {props.cli?.program} {c.name}{" "}
                    {c.options.map((o) => `[${o.flag}]`).join(" ")}
                  </p>
                  <p>{c.help.charAt(0).toUpperCase() + c.help.slice(1)}.</p>
                  <dl className="api-attributes">
                    {c.options.map((o) => (
                      <div key={o.flag}>
                        <dt>
                          <code>{o.flag}</code>
                        </dt>
                        <dd>{o.help.charAt(0).toUpperCase() + o.help.slice(1)}.</dd>
                      </div>
                    ))}
                  </dl>
                </section>
              ))}
            </section>
          )}
          {props.modules.map((mod) => (
            <section className="api-module" key={mod.name}>
              <h2 id={mod.name.replace(/\./g, "-")}>
                <code>{mod.name}</code>
              </h2>
              {mod.doc.summary && (
                <div className="api-module__doc">
                  <DocstringView doc={mod.doc} />
                </div>
              )}
              {mod.constants.map((k) => (
                <section className="api-symbol" key={k.name} aria-labelledby={k.name}>
                  <h3 id={k.name} className="api-symbol__title">
                    <span className="api-symbol__kind">constant</span> {k.name}
                  </h3>
                  <p className="api-signature api-signature--block">
                    {k.name} = {k.value}
                  </p>
                  {k.doc && (
                    <p>
                      <InlineMarkdown text={k.doc} />
                    </p>
                  )}
                </section>
              ))}
              {mod.functions.map((fn) => (
                <FunctionView key={fn.name} fn={fn} importPath={props.importPaths[fn.name] ?? mod.name} />
              ))}
              {mod.classes.map((cls) => (
                <ClassView key={cls.name} cls={cls} importPath={props.importPaths[cls.name] ?? mod.name} />
              ))}
            </section>
          ))}
        </DocsShell>
      </SymbolContext.Provider>
    </Layout>
  );
}

export const getStaticPaths: GetStaticPaths = async () => ({
  paths: referenceGroups.map((g) => ({ params: { group: g.slug } })),
  fallback: false,
});

export const getStaticProps: GetStaticProps<Props> = async ({ params }) => {
  const group = getGroup(String(params?.group));
  if (!group) return { notFound: true };
  const modules = group.modules
    .map((name) => getModule(name))
    .filter((m): m is ApiModule => !!m)
    // Hide private helpers: only public, non-underscore symbols are documented.
    .map((m) => ({
      ...m,
      functions: m.functions.filter((f) => !f.name.startsWith("_")),
      classes: m.classes.filter((c) => !c.name.startsWith("_")),
      constants: m.constants.filter((k) => !k.name.startsWith("_")),
    }));
  const importPaths: Record<string, string> = {};
  const toc: TocEntry[] = [];
  const isCli = group.modules.includes("sage100.__main__");
  if (isCli) {
    toc.push({ id: "cli", text: "Command line", depth: 2 });
    for (const c of api.cli.commands) toc.push({ id: `cli-${c.name}`, text: c.name, depth: 3 });
  }
  for (const m of modules) {
    toc.push({ id: m.name.replace(/\./g, "-"), text: m.name, depth: 2 });
    for (const k of m.constants) toc.push({ id: k.name, text: k.name, depth: 3 });
    for (const f of m.functions) {
      importPaths[f.name] = importPathOf(f.name, m.name);
      toc.push({ id: f.name, text: `${f.name}()`, depth: 3 });
    }
    for (const c of m.classes) {
      importPaths[c.name] = importPathOf(c.name, m.name);
      toc.push({ id: c.name, text: c.name, depth: 3 });
    }
  }
  return {
    props: {
      slug: group.slug,
      title: group.title,
      description: group.description,
      modules: isCli ? modules.filter((m) => m.classes.length + m.functions.length + m.constants.length > 0) : modules,
      importPaths,
      symbols: symbolMap(),
      nav: referenceNav(),
      toc,
      cli: isCli ? api.cli : null,
    },
  };
};
