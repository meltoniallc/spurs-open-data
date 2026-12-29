# Security & Data Provenance Policy

## Dataset Scope & Privacy

`spurs-open-data` publishes strictly public basketball-card reference metadata licensed under [CC BY 4.0](LICENSE):

- **Zero-PII guarantee:** The repository contains no customer records, personal contact details, private account data, or proprietary pricing rules.
- **Null-Means-Unknown doctrine:** Unsourced print runs, serial limits, grader populations, sightings, and assessments remain explicitly `null` or `not_assessed` rather than being invented or inferred.

## Reporting Data Corrections or Provenance Issues

If you notice a checklist discrepancy, broken manufacturer source URL, misclassified Ghost Index citation, or schema mismatch, please open a public issue at:

- [GitHub Issues](https://github.com/meltoniallc/spurs-open-data/issues)

When reporting a data correction, please include:

- The affected file and identifier (such as `releaseId`, `caseId`, or glossary `term` ID).
- A verifiable public reference (for example, an official manufacturer checklist, pack-odds sheet, or archived public citation).

## Reporting Security, Privacy, or Integrity Vulnerabilities

If you discover a security vulnerability, accidental sensitive-data exposure, feed/SVG injection risk, or supply-chain integrity concern, please report it privately through:

- [GitHub Security Advisories](https://github.com/meltoniallc/spurs-open-data/security/advisories/new)

**Do not disclose suspected security or privacy vulnerabilities in public issues.** Please include the affected file path or commit SHA and minimal reproduction details so we can investigate and remediate promptly.
