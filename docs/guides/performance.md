# Performance and caching

Optimisation in this project follows measurements. Until Phase 4 benchmarks
exist on a real installation, the rules are deliberately conservative.

## What is cached

| Data | Scope | Invalidation | Why it is safe |
|---|---|---|---|
| DISPIDs (member name → dispatch id) | process, keyed by interface IID | `sage100.com.clear_dispid_cache()` | DISPIDs are fixed by the interface definition; plain integers, no COM references. Objects without type information use a per-object cache. |
| Discovery results | process, default registry reader only | `sage100.clear_discovery_cache()` | Registry contents change only when Sage is (un)installed or re-registered. |

## What is not cached

* **Live COM objects** (applications, factories, business objects). Their
  validity depends on the connection and the thread; caching them risks
  stale or cross-thread references.
* **Business data** (field values). Sage may change them underneath you;
  re-read what you need.

The Rust library's TTL `FactoryCache` was not connected to any COM call and
was not ported.

## Practical advice

* Keep a connection open for a batch of work instead of reopening per item;
  opening a company is expensive.
* Iterate collections once and read only the fields you need: every property
  read is a COM call.
* Phase 4 will publish benchmarks that separate Python overhead (conversion,
  checks) from COM/Sage time, measured on documented hardware and Sage versions.
