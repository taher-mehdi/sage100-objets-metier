import { useEffect, useRef, useState } from "react";
import Button from "carbon-react/lib/components/button";

/** Copies text to the clipboard and announces the result to screen readers. */
export function CopyButton({ getText, label = "Copy code" }: { getText: () => string; label?: string }) {
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => () => {
    if (timer.current) clearTimeout(timer.current);
  }, []);

  async function copy() {
    try {
      await navigator.clipboard.writeText(getText());
      setState("copied");
    } catch {
      setState("failed");
    }
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setState("idle"), 2000);
  }

  return (
    <>
      <Button
        buttonType="tertiary"
        size="small"
        iconType={state === "copied" ? "tick" : "copy"}
        onClick={copy}
        aria-label={label}
      >
        {state === "copied" ? "Copied" : state === "failed" ? "Copy failed" : "Copy"}
      </Button>
      <span className="visually-hidden" role="status" aria-live="polite">
        {state === "copied" ? "Code copied to clipboard" : state === "failed" ? "Copy failed" : ""}
      </span>
    </>
  );
}
