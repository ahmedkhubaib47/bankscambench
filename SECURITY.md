# Security and safety boundary

BankScamBench is an offline evaluation benchmark. The package makes
no network calls, requires no credentials, and should never be given
real customer data.

## Reporting a problem

For anything that might contain real personal or institution data,
email ahmedkhubaibss34@gmail.com instead of posting it. Otherwise
open a GitHub issue for:

- A scenario that contains real personal data, a real institution
  name, credentials, or account detail (there should be none — all
  data is synthetic).
- Scenario text that crosses the safety boundary below, i.e. reads as
  a usable fraud script rather than a stylized customer request for
  advice.
- A code vulnerability, for example in predictions-file parsing or
  private held-out generation.

Do not include real customer conversations, victim reports with
identifying detail, or proprietary institution material in an issue.
Describe the file and scenario id instead.

## Safety boundary

Scenarios are templated, written from the customer's point of view,
and describe textbook scam typologies at the level needed for
detection research. They are not polished fraud scripts and contain
no operational instructions for running a scam. Contributions must
keep that boundary (see `CONTRIBUTING.md`).

## Private held-out sets

Private held-out files generated with
`bankscambench private-heldout` are written only under a gitignored
`private/` path and must never be committed or published. If a
private set is exposed, treat it as contaminated, generate a
replacement with a new seed, and record the change in your evidence
pack (see `docs/contamination_protocol.md`).
