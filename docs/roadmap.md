# Roadmap and known limitations

See [the migration plan](architecture/migration-plan.md) for the detailed
phases.

## Now (0.1, pre-alpha)

- [x] Source audit and parity inventory of objets_metier_rs
- [x] COM foundation, discovery, conversions, errors, connection lifecycle
- [ ] **Run integration tests on a real Sage 100 test company** (blocking)
- [ ] Record Sage's authentication error codes; raise `SageAuthenticationError`

## 0.2: read model (implemented, pending Sage verification)

- [x] Generic object model: fields, factories, collections
- [x] Enumerations resolved from the installed type library
- [x] Accounting: journals, general accounts, third parties, customers, suppliers, currencies, taxes
- [x] Commercial: articles, families, depots
- [ ] Run `tests/integration/test_read_model.py` on a Sage test company and record results

## Later

- [ ] Writes and accounting entries (`IPMEncoder`)
- [ ] Sales and purchase documents with lines
- [ ] Benchmarks and generated parity table
- [ ] First PyPI release (after maintainer approval)

## Known limitations

- Nothing has been verified against a real Sage installation yet.
- Windows only; 32-bit Python required by Sage's COM library.
- No asynchronous API by design (COM calls are blocking and thread-bound).
- Business objects are read-only; writes and processes come in the next phase.
- Per-gamme stock, prices (`TarifVente…`), statistics needing `DocumentType`, and information libre (`InfoLibre`) are not wrapped yet.

## Good first issues

- Add a docs page for a Sage error message you met, with its HRESULT.
- Submit a compatibility report (`doctor --json` + integration test output).
- Improve `doctor` output (e.g. show the Sage runtime file version).
