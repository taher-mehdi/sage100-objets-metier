import type { GetStaticPaths, GetStaticProps } from "next";
import { MDXRemote, type MDXRemoteSerializeResult } from "next-mdx-remote";
import Pill from "carbon-react/lib/components/pill";
import { Layout } from "@/components/layout/Layout";
import { DocsShell, type ShellNavSection } from "@/components/layout/DocsShell";
import { mdxComponents } from "@/components/mdx/MdxComponents";
import { breadcrumbJsonLd, articleJsonLd } from "@/components/seo/Seo";
import { getAllDocRoutes, getDocNav, getDocPage, type TocEntry } from "@/lib/content";
import { compileMdx } from "@/lib/mdx";

interface Props {
  href: string;
  title: string;
  description: string;
  section: string;
  nav: ShellNavSection[];
  toc: TocEntry[];
  sourcePath: string;
  versionLabel: string;
  versionStatus: string;
  isLatest: boolean;
  latestHref: string | null;
  mdx: MDXRemoteSerializeResult;
}

export default function DocPage(props: Props) {
  const crumbs = [
    { title: "Documentation", href: "/docs" },
    ...(props.href === "/docs" ? [] : [{ title: props.section, href: props.nav.find((s) => s.title === props.section)?.items[0]?.href ?? "/docs" }]),
    ...(props.href === "/docs" ? [] : [{ title: props.title, href: props.href }]),
  ];
  return (
    <Layout
      seo={{
        title: props.title,
        description: props.description,
        path: props.href,
        image: "docs",
        type: "article",
        jsonLd: [
          breadcrumbJsonLd([{ name: "Home", path: "/" }, ...crumbs.map((c) => ({ name: c.title, path: c.href }))]),
          articleJsonLd({ title: props.title, description: props.description, path: props.href }),
        ],
      }}
    >
      <DocsShell
        nav={props.nav}
        currentHref={props.href}
        crumbs={crumbs}
        toc={props.toc}
        title={props.title}
        lead={props.description}
        sourcePath={props.sourcePath}
        navLabel="Documentation"
        versionLabel={`${props.versionLabel} · ${props.versionStatus}`}
        badge={
          <Pill pillRole="tag" size="S">
            {props.section}
          </Pill>
        }
      >
        <MDXRemote {...props.mdx} components={mdxComponents} />
      </DocsShell>
    </Layout>
  );
}

function hrefFromParams(slug: string[] | undefined): string {
  return slug && slug.length > 0 ? `/docs/${slug.join("/")}` : "/docs";
}

export const getStaticPaths: GetStaticPaths = async () => ({
  paths: getAllDocRoutes().map((r) => ({
    params: { slug: r.href === "/docs" ? [] : r.href.replace(/^\/docs\//, "").split("/") },
  })),
  fallback: false,
});

export const getStaticProps: GetStaticProps<Props> = async ({ params }) => {
  const href = hrefFromParams(params?.slug as string[] | undefined);
  const route = getAllDocRoutes().find((r) => r.href === href);
  if (!route) return { notFound: true };
  const navFull = getDocNav(route.version);
  const page = getDocPage(route.version, route.slug);
  const section = navFull.find((s) => s.items.some((i) => i.href === href))?.title ?? "Documentation";
  return {
    props: {
      href,
      title: page.frontmatter.title,
      description: page.frontmatter.description,
      section,
      nav: navFull.map((s) => ({ title: s.title, items: s.items.map((i) => ({ title: i.title, href: i.href })) })),
      toc: page.toc,
      sourcePath: page.sourcePath,
      versionLabel: route.version.label,
      versionStatus: route.version.status,
      isLatest: route.version.latest,
      latestHref: route.version.latest ? null : "/docs",
      mdx: await compileMdx(page.body),
    },
  };
};
