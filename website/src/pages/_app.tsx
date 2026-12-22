import type { AppProps } from "next/app";
import { useRouter } from "next/router";
import { useEffect } from "react";
import CarbonProvider from "carbon-react/lib/components/carbon-provider";
import GlobalStyle from "carbon-react/lib/style/global-style";
import TokensWrapper from "carbon-react/lib/components/tokens-wrapper";
import { sageTheme } from "carbon-react/lib/style/themes";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "@fontsource/jetbrains-mono/400.css";
import "@fontsource/jetbrains-mono/600.css";
import "@/styles/globals.css";
import { SearchProvider } from "@/components/search/SearchContext";

/**
 * Carbon renders plain <a href> elements. Route same-origin clicks through the
 * Next.js router so navigation stays client-side, without wrapping every
 * Carbon component.
 */
function useClientSideLinks() {
  const router = useRouter();
  useEffect(() => {
    function onClick(event: MouseEvent) {
      if (event.defaultPrevented || event.button !== 0) return;
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const anchor = (event.target as Element | null)?.closest?.("a");
      if (!anchor || anchor.target === "_blank" || anchor.hasAttribute("download")) return;
      const href = anchor.getAttribute("href");
      if (!href || !href.startsWith("/") || href.startsWith("//")) return;
      if (anchor.dataset.nextLink === "true") return; // already a next/link
      event.preventDefault();
      void router.push(href);
    }
    document.addEventListener("click", onClick);
    return () => document.removeEventListener("click", onClick);
  }, [router]);
}

export default function App({ Component, pageProps }: AppProps) {
  useClientSideLinks();
  return (
    // TokensWrapper injects the global design tokens (--global-*, component
    // tokens) that Carbon components use, including inside portals (dialogs).
    <CarbonProvider theme={sageTheme}>
      <TokensWrapper>
        <GlobalStyle />
        <SearchProvider>
          <Component {...pageProps} />
        </SearchProvider>
      </TokensWrapper>
    </CarbonProvider>
  );
}
