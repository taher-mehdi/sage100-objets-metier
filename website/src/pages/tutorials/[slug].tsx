import type { GetStaticPaths, GetStaticProps } from "next";
import { MDXRemote, type MDXRemoteSerializeResult } from "next-mdx-remote";
import Pill from "carbon-react/lib/components/pill";
import { Layout } from "@/components/layout/Layout";
import { DocsShell, type ShellNavSection } from "@/components/layout/DocsShell";
import { mdxComponents } from "@/components/mdx/MdxComponents";
import { articleJsonLd, breadcrumbJsonLd } from "@/components/seo/Seo";
import { getTutorial, getTutorials, type TocEntry } from "@/lib/content";
import { compileMdx } from "@/lib/mdx";

interface Props {
  slug: string;
  title: string;
  description: string;
  level: string;
  duration: string;
  toc: TocEntry[];
  sourcePath: string;
  nav: ShellNavSection[];
  mdx: MDXRemoteSerializeResult;
}

export default function TutorialPage(props: Props) {
  const href = `/tutorials/${props.slug}`;
  const crumbs = [
    { title: "Tutorials", href: "/tutorials" },
    { title: props.title, href },
  ];
  return (
    <Layout
      seo={{
        title: props.title,
        description: props.description,
        path: href,
        image: "tutorials",
        type: "article",
        jsonLd: [
          breadcrumbJsonLd([{ name: "Home", path: "/" }, ...crumbs.map((c) => ({ name: c.title, path: c.href }))]),
          articleJsonLd({ title: props.title, description: props.description, path: href, section: "Tutorials" }),
        ],
      }}
    >
      <DocsShell
        nav={props.nav}
        currentHref={href}
        crumbs={crumbs}
        toc={props.toc}
        title={props.title}
        lead={props.description}
        sourcePath={props.sourcePath}
        navLabel="Tutorials"
        badge={
          <span className="page-badges">
            {props.level && <Pill pillRole="tag" size="S">{props.level}</Pill>}
            {props.duration && <Pill pillRole="tag" size="S">{props.duration}</Pill>}
          </span>
        }
      >
        <MDXRemote {...props.mdx} components={mdxComponents} />
      </DocsShell>
    </Layout>
  );
}

export const getStaticPaths: GetStaticPaths = async () => ({
  paths: getTutorials().map((t) => ({ params: { slug: t.slug } })),
  fallback: false,
});

export const getStaticProps: GetStaticProps<Props> = async ({ params }) => {
  const slug = String(params?.slug);
  const all = getTutorials();
  const meta = all.find((t) => t.slug === slug);
  if (!meta) return { notFound: true };
  const page = getTutorial(slug);
  return {
    props: {
      slug,
      title: meta.title,
      description: meta.description,
      level: meta.level,
      duration: meta.duration,
      toc: page.toc,
      sourcePath: page.sourcePath,
      nav: [
        { title: "Tutorials", items: [{ title: "All tutorials", href: "/tutorials" }] },
        { title: "Step by step", items: all.map((t) => ({ title: t.title, href: t.href })) },
      ],
      mdx: await compileMdx(page.body),
    },
  };
};
