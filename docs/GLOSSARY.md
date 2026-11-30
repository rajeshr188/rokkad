---
status: active
owner: project
updated: 2026-11-29
tags: [glossary, domain-language]
related: [domain/party.md, domain/pawn-mvp-workflows.md, architecture/control-plane-contracts.md]
---

# Glossary

## Pawn lending

- **Workspace** is the operating boundary for records and staff access. A Workspace may operate more than one licensed register.
- **Licence** records the licensed premises and operating authority. **Series** identifies a loan-numbering register within a licence.
- **Ticket number** is the printed loan reference within a register. Identify the register as well when numbers repeat across registers.
- **Party** is a person or organization recorded by the Workspace. A borrower is a Party linked to a loan.
- **Pledge** is the collateral held against a loan. **Custody** describes which articles are held, where they are kept and when they are handed over.
- **Buying rate** is a dated metal price used in valuation where the lending rules call for one. **Appraisal** is the assessed value of an article. **Pure weight** is the metal weight after adjusting for purity.
- **Accepted balance** is the recorded amount owed, supported by the agreement and accepted activity. A **payoff estimate** quotes the amount due for a specified date and can depend on the available balance evidence.
- **Cash daybook** shows known cash movements on their business dates. A missing historical amount remains unconfirmed.

## Application boundaries

- **Facade** is an app's public interface for other apps.
- **Selector** reads and prepares existing data. A **command** validates and records a business operation.

## Historical terminology

- **Contact** and **Girvi** were the earlier customer and pledging apps. **DEA** was the double-entry accounting app. Their prior designs are in the [archive](archive/README.md).
