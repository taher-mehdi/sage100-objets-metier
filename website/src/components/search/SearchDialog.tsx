import { useRouter } from "next/router";
import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import MiniSearch, { type SearchResult } from "minisearch";
import Dialog from "carbon-react/lib/components/dialog";
import Search from "carbon-react/lib/components/search";
import Pill from "carbon-react/lib/components/pill";
import Loader from "carbon-react/lib/components/loader";

export interface SearchDocument {
  id: string;
  title: string;
  heading: string;
  href: string;
  section: string;
  text: string;
  excerpt: string;
}

let indexPromise: Promise<MiniSearch<SearchDocument>> | null = null;

/** Fetch the prebuilt index (public/search-index.json) once per session. */
function loadIndex(): Promise<MiniSearch<SearchDocument>> {
  indexPromise ??= fetch("/search-index.json")
    .then((r) => {
      if (!r.ok) throw new Error(`search index: HTTP ${r.status}`);
      return r.json() as Promise<SearchDocument[]>;
    })
    .then((docs) => {
      const mini = new MiniSearch<SearchDocument>({
        fields: ["title", "heading", "text"],
        storeFields: ["title", "heading", "href", "section", "excerpt"],
        searchOptions: { boost: { title: 4, heading: 2 }, prefix: true, fuzzy: 0.15, combineWith: "AND" },
      });
      mini.addAll(docs);
      return mini;
    })
    .catch((error: unknown) => {
      indexPromise = null;
      throw error;
    });
  return indexPromise;
}

type Hit = SearchResult & Pick<SearchDocument, "title" | "heading" | "href" | "section" | "excerpt">;

const SECTION_COLOR: Record<string, "green" | "blue" | "purple" | "teal" | "orange" | "grey"> = {
  Documentation: "green",
  "API reference": "blue",
  Tutorials: "purple",
  Examples: "teal",
  FAQ: "orange",
};

export default function SearchDialog({ onClose }: { onClose: () => void }) {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [index, setIndex] = useState<MiniSearch<SearchDocument> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [active, setActive] = useState(0);
  const listRef = useRef<HTMLUListElement>(null);

  useEffect(() => {
    let alive = true;
    loadIndex()
      .then((mini) => alive && setIndex(mini))
      .catch(() => alive && setError("The search index could not be loaded."));
    return () => {
      alive = false;
    };
  }, []);

  const results = useMemo<Hit[]>(() => {
    if (!index || query.trim().length < 2) return [];
    return (index.search(query.trim()) as Hit[]).slice(0, 12);
  }, [index, query]);

  useEffect(() => {
    listRef.current?.querySelector<HTMLElement>(`[data-index="${active}"]`)?.scrollIntoView({ block: "nearest" });
  }, [active]);

  function go(href: string) {
    onClose();
    void router.push(href);
  }

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (!results.length) return;
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActive((i) => (i + 1) % results.length);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActive((i) => (i - 1 + results.length) % results.length);
    } else if (event.key === "Enter") {
      const hit = results[active];
      if (hit) {
        event.preventDefault();
        go(hit.href);
      }
    }
  }

  const statusId = "search-status";
  return (
    <Dialog open onCancel={onClose} title="Search the documentation" size="medium-large" showCloseIcon aria-describedby={statusId}>
      <div onKeyDownCapture={onKeyDown} className="search-dialog">
        <Search
          value={query}
          onChange={(ev) => {
            setQuery(ev.target.value);
            setActive(0);
          }}
          placeholder="Search docs, API, tutorials… e.g. open_commercial"
          aria-label="Search query"
          searchWidth="100%"
          triggerOnClear
        />
        <p id={statusId} className="search-dialog__status" role="status" aria-live="polite">
          {error
            ? error
            : !index
              ? "Loading the search index…"
              : query.trim().length < 2
                ? "Type at least two characters. Use ↑ ↓ to move and Enter to open."
                : `${results.length} result${results.length === 1 ? "" : "s"}`}
        </p>
        {!index && !error && <Loader loaderLabel="Loading the search index" />}
        {results.length > 0 && (
          <ul className="search-dialog__results" ref={listRef} role="listbox" aria-label="Search results">
            {results.map((hit, i) => (
              <li key={hit.id} role="option" aria-selected={i === active} data-index={i}>
                <a
                  href={hit.href}
                  className={i === active ? "is-active" : undefined}
                  onMouseEnter={() => setActive(i)}
                  onClick={(e) => {
                    e.preventDefault();
                    go(hit.href);
                  }}
                >
                  <span className="search-dialog__head">
                    <Pill pillRole="tag" variant={SECTION_COLOR[hit.section] ?? "grey"} size="S">
                      {hit.section}
                    </Pill>
                    <strong>{hit.title}</strong>
                    {hit.heading && hit.heading !== hit.title && <span className="search-dialog__heading">› {hit.heading}</span>}
                  </span>
                  {hit.excerpt && <span className="search-dialog__excerpt">{hit.excerpt}</span>}
                </a>
              </li>
            ))}
          </ul>
        )}
        {index && query.trim().length >= 2 && results.length === 0 && (
          <p className="search-dialog__empty">No results for “{query}”. Try a class, method or Sage member name.</p>
        )}
      </div>
    </Dialog>
  );
}
