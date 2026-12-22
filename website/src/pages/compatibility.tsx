import type { GetStaticProps } from "next";
import { MDXRemote, type MDXRemoteSerializeResult } from "next-mdx-remote";
import { Layout } from "@/components/layout/Layout";
import { mdxComponents } from "@/components/mdx/MdxComponents";
import { getStandalonePage } from "@/lib/content";
import { compileMdx } from "@/lib/mdx";

interface Props {
  title: string;
  description: string;
  mdx: MDXRemoteSerializeResult;
}

export default function CompatibilityPage({ title, description, mdx }: Props) {
  return (
    <Layout seo={{ title, description, path: "/compatibility" }}>
      <div className="container page-section narrow">
        <header className="page-header">
          <h1>{title}</h1>
          <p className="page-header__lead">{description}</p>
        </header>
        <article className="prose">
          <MDXRemote {...mdx} components={mdxComponents} />
        </article>
      </div>
    </Layout>
  );
}

export const getStaticProps: GetStaticProps<Props> = async () => {
  const page = getStandalonePage("compatibility");
  return {
    props: { title: page.frontmatter.title, description: page.frontmatter.description, mdx: await compileMdx(page.body) },
  };
};
