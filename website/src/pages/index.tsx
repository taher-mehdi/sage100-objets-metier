import type { GetStaticProps } from "next";
import Link from "next/link";
import { MDXRemote, type MDXRemoteSerializeResult } from "next-mdx-remote";
import Button from "carbon-react/lib/components/button";
import Pill from "carbon-react/lib/components/pill";
import { Layout } from "@/components/layout/Layout";
import { ArchitectureDiagram } from "@/components/mdx/ArchitectureDiagram";
import { Card, CardGrid } from "@/components/mdx/Cards";
import { HighlightedCode } from "@/components/mdx/CodeBlock";
import { mdxComponents } from "@/components/mdx/MdxComponents";
import { Status, type StatusKind } from "@/components/mdx/Status";
import { absoluteUrl, questionsUrl, site } from "@/config/site";
import capabilities from "../../content/home/capabilities.json";
import { getStandalonePageFrom } from "@/lib/content";
import { compileMdx, highlight } from "@/lib/mdx";

interface Props {
  quickstart: MDXRemoteSerializeResult;
  installCode: string;
  installHtml: string;
}

const INSTALL = `git clone ${site.github.url}
cd ${site.github.repo.split("/")[1] ?? "sage100-objets-metier"}
py -3.12-32 -m venv .venv
.venv\\Scripts\\activate
python -m pip install -e .
python -m sage100 doctor`;

export default function Home({ quickstart, installCode, installHtml }: Props) {
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "SoftwareSourceCode",
    name: site.name,
    description: site.description,
    url: absoluteUrl("/"),
    codeRepository: site.github.url,
    programmingLanguage: "Python",
    runtimePlatform: "Windows, CPython 3.11+ (32-bit)",
    license: "https://opensource.org/licenses/MIT",
    version: site.libraryVersion,
    creativeWorkStatus: "Pre-alpha",
    publisher: { "@type": "Organization", name: site.organisation },
  };

  return (
    <Layout seo={{ path: "/", jsonLd }}>
      <section className="hero">
        <div className="container hero__inner">
          <div className="hero__copy">
            <p className="hero__eyebrow">
              <Pill pillRole="status" colorVariant="warning" size="S">
                {`Pre-alpha · ${site.libraryVersion}`}
              </Pill>
              <span>Open source · MIT · Read-only today</span>
            </p>
            <h1 className="hero__title">
              Sage 100 Business Objects, <span>directly from Python.</span>
            </h1>
            <p className="hero__subtitle">
              Bring the power of Sage 100 Objets Métiers to Python developers. Build ERP integrations and automate
              business operations without switching to C#.
            </p>
            <div className="button-row">
              <Button buttonType="primary" size="large" href="/docs">
                Get started
              </Button>
              <Button buttonType="secondary" size="large" href="/reference">
                API reference
              </Button>
              <Button buttonType="tertiary" size="large" href={site.github.url} target="_blank" rel="noopener noreferrer" iconType="link" iconPosition="after">
                View on GitHub
              </Button>
            </div>
          </div>
          <div className="hero__code">
            <MDXRemote {...quickstart} components={mdxComponents} />
          </div>
        </div>
      </section>

      <section className="home-section" aria-labelledby="what-is-it">
        <div className="container home-split">
          <div>
            <h2 id="what-is-it" className="section-title">
              What PySage100 is
            </h2>
            <p>
              <code>{site.packageName}</code> is a Python package that drives Sage 100 (France) Objets Métiers, the COM
              automation layer Sage ships for Comptabilité and Gestion commerciale. It wraps the Sage business objects
              in typed Python classes so you can read accounting and commercial data from scripts, services and data
              pipelines.
            </p>
            <p>
              It talks to the installed <code>Objets100c.dll</code> through COM with pywin32. It does not include any
              Sage component: you need your own licensed Sage installation.
            </p>
            <p className="home-note">
              PySage100 is an independent community project. It is not developed, endorsed or supported by Sage.
            </p>
          </div>
          <div>
            <h2 className="section-title" id="install">
              Install
            </h2>
            <p>
              The package is <strong>not on PyPI yet</strong>. Install it from source in a <strong>32-bit</strong>{" "}
              Python 3.11+ on Windows, then check your installation with <code>doctor</code>:
            </p>
            <HighlightedCode html={installHtml} code={installCode} label="Windows cmd" />
            <p className="home-note">
              Editable installs need the project&apos;s <code>pyproject.toml</code>.{" "}
              <Link href="/docs/installation">Read the installation guide</Link> for prerequisites and known gaps.
            </p>
          </div>
        </div>
      </section>

      <section className="home-section home-section--alt" aria-labelledby="capabilities">
        <div className="container">
          <h2 id="capabilities" className="section-title">
            Capabilities
          </h2>
          <p className="section-lead">
            Every status reflects the code as it is today. &ldquo;Awaiting Sage verification&rdquo; means
            implemented and unit-tested against test doubles, but not yet run on a real Sage company.
          </p>
          <ul className="capability-grid">
            {capabilities.map((c) => (
              <li key={c.title} className="capability">
                <Status kind={c.status as StatusKind} />
                <h3>
                  <Link href={c.href} data-next-link="true">
                    {c.title}
                  </Link>
                </h3>
                <p>{c.text}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="home-section" aria-labelledby="architecture">
        <div className="container home-split home-split--wide">
          <div>
            <h2 id="architecture" className="section-title">
              How it works
            </h2>
            <p>
              Your code calls typed wrappers. A thin COM layer checks threads, caches dispatch IDs, converts values and
              translates HRESULTs into Python exceptions. pywin32 performs the COM calls into Sage&apos;s in-process
              DLL, which reads the company database.
            </p>
            <p>
              Because <code>Objets100c.dll</code> is a 32-bit in-process server, the Python interpreter must be 32-bit
              too.
            </p>
            <p>
              <Link href="/docs/architecture">Read the architecture guide</Link>
            </p>
          </div>
          <ArchitectureDiagram compact />
        </div>
      </section>

      <section className="home-section home-section--alt" aria-labelledby="explore">
        <div className="container">
          <h2 id="explore" className="section-title">
            Explore the documentation
          </h2>
          <CardGrid>
            <Card title="Requirements" href="/docs/requirements">
              Windows, 32-bit CPython 3.11+, pywin32 and a licensed Sage 100 with Objets Métiers.
            </Card>
            <Card title="First connection" href="/docs/first-connection">
              Open a company, check who is connected and read your first customer.
            </Card>
            <Card title="Business objects" href="/docs/business-objects">
              Factories, objects, collections and how they map to Sage interfaces.
            </Card>
            <Card title="Tutorials" href="/tutorials">
              CSV exports, aged receivables, stock valuation and background workers.
            </Card>
            <Card title="Examples" href="/examples">
              The runnable scripts shipped with the library.
            </Card>
            <Card title="Feature inventory" href="/docs/feature-inventory">
              Exactly what is implemented, tested, pending and planned.
            </Card>
          </CardGrid>
        </div>
      </section>

      <section className="home-section" aria-labelledby="community">
        <div className="container cta">
          <div>
            <h2 id="community" className="section-title">
              Build it with us
            </h2>
            <p>
              The project needs people who run Sage 100: try it on a test company and send a compatibility report, ask
              questions, or wrap the next Sage object. Contributions of any size are welcome.
            </p>
          </div>
          <div className="button-row">
            <Button buttonType="primary" href="/community">
              Join the community
            </Button>
            <Button buttonType="secondary" href="/docs/contributing">
              Contribute
            </Button>
            <Button buttonType="tertiary" href={questionsUrl()} target="_blank" rel="noopener noreferrer">
              Ask a question
            </Button>
          </div>
        </div>
      </section>
    </Layout>
  );
}

export const getStaticProps: GetStaticProps<Props> = async () => {
  const page = getStandalonePageFrom("home", "quickstart");
  return {
    props: {
      quickstart: await compileMdx(page.body),
      installCode: INSTALL,
      installHtml: await highlight(INSTALL, "bat"),
    },
  };
};
