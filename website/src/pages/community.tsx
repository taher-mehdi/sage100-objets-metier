import Link from "next/link";
import Button from "carbon-react/lib/components/button";
import { Layout } from "@/components/layout/Layout";
import { Callout } from "@/components/mdx/Callout";
import { questionsUrl, site } from "@/config/site";

const CATEGORIES: { name: string; text: string }[] = [
  { name: "Announcements", text: "Releases, roadmap updates and breaking changes, posted by maintainers." },
  { name: "Installation & Configuration", text: "32-bit Python, pywin32, COM registration, company files and credentials." },
  { name: "Python Development", text: "Using the sage100 API: connections, threading, data types and patterns." },
  { name: "Sage 100 Objets Métiers", text: "How Sage objects and properties behave, beyond what the library wraps today." },
  { name: "Integration Examples", text: "Exports, reports, BI pipelines and other integrations built on PySage100." },
  { name: "Bugs & Troubleshooting", text: "Help diagnosing errors before opening an issue. Include your doctor report." },
  { name: "Feature Requests", text: "Ideas for new wrappers and capabilities, discussed before they become issues." },
  { name: "Show & Tell", text: "Share what you built, with screenshots or write-ups." },
];

function Action({ title, text, href, label, external = true }: { title: string; text: string; href: string; label: string; external?: boolean }) {
  return (
    <div className="action-card">
      <h3>{title}</h3>
      <p>{text}</p>
      <Button
        buttonType="secondary"
        size="small"
        href={href}
        {...(external ? { target: "_blank", rel: "noopener noreferrer", iconType: "link" as const, iconPosition: "after" as const } : {})}
      >
        {label}
      </Button>
    </div>
  );
}

export default function CommunityPage() {
  const askWhere = site.forum.enabled ? "the forum" : site.github.discussionsEnabled ? "GitHub Discussions" : "GitHub Issues";
  return (
    <Layout
      seo={{
        title: "Community",
        description: "Ask questions, report bugs, request features, share integrations and contribute to PySage100.",
        path: "/community",
        image: "community",
      }}
    >
      <div className="container page-section">
        <header className="page-header narrow">
          <h1>Community</h1>
          <p className="page-header__lead">
            PySage100 is built in the open by Python developers who work with Sage 100. The project is young: the
            fastest way to help is to try it on your installation and tell us what happened.
          </p>
        </header>

        <section aria-labelledby="get-involved">
          <h2 id="get-involved" className="section-title">Get involved</h2>
          <div className="action-grid">
            <Action
              title="Ask a question"
              text={`Stuck on installation, COM registration or the API? Ask on ${askWhere}. Search first; your question may already have an answer.`}
              href={questionsUrl()}
              label="Ask a question"
            />
            <Action
              title="Report a bug"
              text="Something behaves differently from the documentation? Open an issue with your python -m sage100 doctor --json output."
              href={site.github.newBug}
              label="Report a bug"
            />
            <Action
              title="Request a feature"
              text="Need a Sage object or method that is not wrapped yet? Describe your use case and the Objets Métiers interface involved."
              href={site.github.newFeature}
              label="Request a feature"
            />
            <Action
              title="Share an integration"
              text={`Built something with PySage100? Share it in ${site.forum.enabled ? "the Show & Tell category" : site.github.discussionsEnabled ? "Discussions (Show and tell)" : "an issue labelled show-and-tell"}.`}
              href={
                site.forum.enabled
                  ? site.forum.url
                  : site.github.discussionsEnabled
                    ? `${site.github.discussions}/new?category=show-and-tell`
                    : `${site.github.issues}/new?labels=show-and-tell`
              }
              label="Share your work"
            />
            <Action
              title="Report compatibility"
              text="Tell us which Sage 100 version, Windows edition and Python build you ran it on. This is the most valuable contribution right now."
              href={site.github.newCompatibility}
              label="Send a report"
            />
            <Action
              title="Contribute code or docs"
              text="Fix a bug, wrap a new object, improve a page. The contributing guide explains the setup and test suite."
              href="/docs/contributing"
              label="Read the contributing guide"
              external={false}
            />
          </div>
        </section>

        <section aria-labelledby="forum" className="community-section narrow">
          <h2 id="forum" className="section-title">Discussion forum</h2>
          {site.forum.enabled ? (
            <>
              <p>
                Longer conversations happen on the community forum, organised in the categories below.
              </p>
              <Button buttonType="primary" href={site.forum.url} target="_blank" rel="noopener noreferrer" iconType="link" iconPosition="after">
                Open the forum
              </Button>
            </>
          ) : (
            <Callout type="info" title="No forum yet">
              <p>
                A dedicated forum is planned once there is enough activity to sustain it, most likely a hosted{" "}
                <a href="https://www.discourse.org/" target="_blank" rel="noopener noreferrer">
                  Discourse
                </a>{" "}
                instance (free hosting is available to open-source projects). Until then, use{" "}
                {site.github.discussionsEnabled ? (
                  <a href={site.github.discussions} target="_blank" rel="noopener noreferrer">
                    GitHub Discussions
                  </a>
                ) : (
                  <a href={site.github.issues} target="_blank" rel="noopener noreferrer">
                    GitHub Issues
                  </a>
                )}
                . The categories below are the proposed structure.
              </p>
            </Callout>
          )}
          <ul className="category-list">
            {CATEGORIES.map((c) => (
              <li key={c.name}>
                <strong>{c.name}</strong>
                <span>{c.text}</span>
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="guidelines" className="community-section narrow prose">
          <h2 id="guidelines" className="section-title">Community guidelines</h2>
          <ul>
            <li>
              Be respectful and patient. Everyone here is a volunteer. The{" "}
              <a href={site.github.codeOfConduct} target="_blank" rel="noopener noreferrer">
                Code of Conduct
              </a>{" "}
              applies to every space.
            </li>
            <li>
              <strong>Never post credentials, company files or customer data.</strong> Redact passwords, server names
              and personal information from logs and doctor reports.
            </li>
            <li>
              Do not share Sage binaries, installers, licence keys or the proprietary Sage documentation. Link to
              official Sage resources instead.
            </li>
            <li>
              Include versions: Windows, Python (and whether it is 32-bit), pywin32, Sage 100 and the{" "}
              <code>sage100</code> version.
            </li>
            <li>
              PySage100 is not a Sage product. For licensing, accounting or product questions about Sage itself,
              contact Sage or your Sage partner.
            </li>
            <li>
              Security problems go to the maintainers privately, not in public issues. See the{" "}
              <Link href="/docs/contributing#reporting-a-security-problem">contributing guide</Link>.
            </li>
          </ul>
        </section>
      </div>
    </Layout>
  );
}
