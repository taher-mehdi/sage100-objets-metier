import Pill from "carbon-react/lib/components/pill";
import styles from "./ArchitectureDiagram.module.css";

const LAYERS = [
  { name: "Your Python application", detail: "open_accounting() · cpta.customers.read(\"CARAT\") · customer.solde()", kind: "app" },
  { name: "sage100 typed API", detail: "client · modules.accounting · modules.commercial · objects (fields, factories, collections)", kind: "lib" },
  { name: "sage100.com", detail: "ComScope thread checks · DISPID cache · VARIANT conversion · HRESULT → exceptions", kind: "lib" },
  { name: "pywin32", detail: "pythoncom · IDispatch::GetIDsOfNames / Invoke · CoCreateInstance in a single-threaded apartment", kind: "dep" },
  { name: "Sage 100 Objets Métiers", detail: "Objets100c.dll (32-bit COM) · BSCPTAApplication100c · BSCIALApplication100c", kind: "sage" },
  { name: "Sage company database", detail: ".mae / .gcm files, or SQL Server (CompanyServer / CompanyDatabaseName)", kind: "data" },
] as const;

const ARROWS = ["typed calls", "get / call / set", "ComBackend protocol", "COM automation (in-process)", "Sage engine"];

/** Accessible layer diagram of how a Python call reaches Sage. */
export function ArchitectureDiagram({ compact = false }: { compact?: boolean }) {
  return (
    <figure className={`${styles.figure} ${compact ? styles.compact : ""}`} aria-labelledby="arch-caption">
      <ol className={styles.stack}>
        {LAYERS.map((layer, i) => (
          <li key={layer.name} className={styles.item}>
            <div className={`${styles.layer} ${styles[layer.kind]}`}>
              <div className={styles.head}>
                <span className={styles.name}>{layer.name}</span>
                {layer.kind === "lib" && (
                  <Pill pillRole="tag" variant="green">
                    PySage100
                  </Pill>
                )}
                {layer.kind === "sage" && (
                  <Pill pillRole="tag" variant="grey">
                    Proprietary, not included
                  </Pill>
                )}
              </div>
              {!compact && <span className={styles.detail}>{layer.detail}</span>}
            </div>
            {i < ARROWS.length && (
              <span className={styles.arrow} aria-hidden="true">
                <span className={styles.arrowLine} />
                <span className={styles.arrowLabel}>{ARROWS[i]}</span>
              </span>
            )}
          </li>
        ))}
      </ol>
      <figcaption id="arch-caption" className={styles.caption}>
        A Python call passes through the typed API and the COM layer, then pywin32 invokes Sage&apos;s COM objects
        in-process. Discovery (<code>sage100.discover</code>) reads the Windows registry beforehand to find a COM class
        this Python can load.
      </figcaption>
    </figure>
  );
}
