import type { GetStaticProps } from "next";
import { MDXRemote, type MDXRemoteSerializeResult } from "next-mdx-remote";
import { Layout } from "@/components/layout/Layout";
import { FaqContext, type FaqItem } from "@/components/mdx/Faq";
import { mdxComponents } from "@/components/mdx/MdxComponents";
import { getStandalonePage, plainText } from "@/lib/content";
import { compileMdx } from "@/lib/mdx";

interface Props {
  title: string;
  description: string;
  items: FaqItem[];
  /** Answers as plain text, for the FAQPage structured data. */
  plainAnswers: string[];
  mdx: MDXRemoteSerializeResult;
}

export default function FaqPage({ title, description, items, plainAnswers, mdx }: Props) {
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: items.map((i, n) => ({
      "@type": "Question",
      name: i.question,
      acceptedAnswer: { "@type": "Answer", text: plainAnswers[n] ?? "" },
    })),
  };
  return (
    <Layout seo={{ title, description, path: "/faq", jsonLd }}>
      <div className="container page-section narrow">
        <header className="page-header">
          <h1>{title}</h1>
          <p className="page-header__lead">{description}</p>
        </header>
        <article className="prose">
          <FaqContext.Provider value={items}>
            <MDXRemote {...mdx} components={mdxComponents} />
          </FaqContext.Provider>
        </article>
      </div>
    </Layout>
  );
}

export const getStaticProps: GetStaticProps<Props> = async () => {
  const page = getStandalonePage("faq");
  const items = (page.frontmatter.items ?? []) as FaqItem[];
  return {
    props: {
      title: page.frontmatter.title,
      description: page.frontmatter.description,
      items,
      plainAnswers: items.map((i) => plainText(i.answer)),
      mdx: await compileMdx(page.body),
    },
  };
};
