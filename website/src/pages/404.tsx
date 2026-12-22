import Link from "next/link";
import Button from "carbon-react/lib/components/button";
import { Layout } from "@/components/layout/Layout";
import { useSearch } from "@/components/search/SearchContext";

export default function NotFound() {
  const search = useSearch();
  return (
    <Layout seo={{ title: "Page not found", path: "/404", noindex: true }}>
      <div className="container page-section narrow not-found">
        <p className="not-found__code">404</p>
        <h1>This page does not exist</h1>
        <p>The link may be outdated, or the page may have moved during the pre-alpha phase.</p>
        <div className="button-row">
          <Button buttonType="primary" onClick={search.open} iconType="search">
            Search the docs
          </Button>
          <Button buttonType="secondary" href="/docs">
            Documentation home
          </Button>
        </div>
        <p>
          Or go back to the <Link href="/">home page</Link>.
        </p>
      </div>
    </Layout>
  );
}
