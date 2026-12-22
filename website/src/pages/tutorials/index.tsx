import type { GetStaticProps } from "next";
import Link from "next/link";
import Pill from "carbon-react/lib/components/pill";
import { Layout } from "@/components/layout/Layout";
import { Callout } from "@/components/mdx/Callout";
import { getTutorials, type TutorialMeta } from "@/lib/content";

export default function TutorialsIndex({ tutorials }: { tutorials: TutorialMeta[] }) {
  return (
    <Layout
      seo={{
        title: "Tutorials",
        description: "Step-by-step tutorials for building Sage 100 integrations in Python with PySage100.",
        path: "/tutorials",
        image: "tutorials",
      }}
    >
      <div className="container page-section narrow">
        <header className="page-header">
          <h1>Tutorials</h1>
          <p className="page-header__lead">
            Step-by-step guides that build small, real integrations with the current read-only API. Each one uses only
            methods that exist in the library today.
          </p>
        </header>
        <Callout type="warning" title="Not yet verified against a live Sage installation">
          <p>
            The code in these tutorials runs against the library&apos;s test doubles in CI. Behaviour against a real
            Sage 100 company has not been confirmed yet. See <Link href="/compatibility">Compatibility</Link>.
          </p>
        </Callout>
        <ol className="tutorial-list">
          {tutorials.map((t, i) => (
            <li key={t.slug}>
              <Link href={t.href} className="tutorial-card" data-next-link="true">
                <span className="tutorial-card__number" aria-hidden="true">
                  {i + 1}
                </span>
                <span className="tutorial-card__body">
                  <strong className="tutorial-card__title">{t.title}</strong>
                  <span className="tutorial-card__desc">{t.description}</span>
                  <span className="tutorial-card__meta">
                    {t.level && <Pill pillRole="tag" size="S">{t.level}</Pill>}
                    {t.duration && <Pill pillRole="tag" size="S">{t.duration}</Pill>}
                  </span>
                </span>
              </Link>
            </li>
          ))}
        </ol>
      </div>
    </Layout>
  );
}

export const getStaticProps: GetStaticProps = async () => ({ props: { tutorials: getTutorials() } });
