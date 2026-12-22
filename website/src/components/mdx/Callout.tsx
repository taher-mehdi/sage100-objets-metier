import type { ReactNode } from "react";
import Message from "carbon-react/lib/components/message";

type CalloutType = "note" | "info" | "tip" | "warning" | "danger";

const VARIANT: Record<CalloutType, "info" | "success" | "warning" | "error"> = {
  note: "info",
  info: "info",
  tip: "success",
  warning: "warning",
  danger: "error",
};

/** Documentation callout built on Carbon's Message component. */
export function Callout({ type = "note", title, children }: { type?: CalloutType; title?: string; children: ReactNode }) {
  return (
    <div className="callout">
      <Message variant={VARIANT[type]} title={title} showCloseIcon={false}>
        {children}
      </Message>
    </div>
  );
}
