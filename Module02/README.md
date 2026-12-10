
---

## Scenario - A mid-size insurance company's claims processes 
A mid-size insurance company's claims team processes 300 first-notice-of-loss (FNOL) reports per day. Each report arrives as unstructured text (email, phone transcript, web form) and must be: triaged by severity, validated against policy coverage, routed to the appropriate adjuster, and acknowledged to the claimant — all within 2 hours of receipt. Currently, a team of 12 specialists handles this manually. Average handling time is 22 minutes per claim. Error rate on routing: 18%. SLA breach rate: 31%.

The client wants to explore whether AI can handle most of this. They are open to full automation where appropriate but insist on human oversight for high-value or ambiguous claims. They have a modern CRM with APIs, a legacy policy administration system with SOAP endpoints, and a document management system. They have no AI infrastructure today

 # Given facts

| Given case fact (invented) | Used in |

| ~300 FNOL(first-notice-of-loss) per day| Deliverable 1 problem statement |
- 3 input channels(email, phone transcript, web form) providing report in unstructured text format
- **Actions needed for each FNOL report**
    * Triage by severity
    * Validate against policy coverage
    * Route to the appropriate adjuster
    * Acknowledge to the claimant

- SLA for all 4 actions 2 hours of receipt
- 12 specialists handles claims manually
- Average handling time is 22 minutes per claim
- Error rate on routing: 18%.
-  SLA breach rate: 31%.
- **Systems in place**
    * Modern CRM with APIs
    * a legacy policy administration system with SOAP endpoints
    * a document management system.
    * no AI infrastructure today

 # what's implied

 - Specialists complete all 4 Actions needed for each FNOL report
    * Triage by severity
    * Validate against policy coverage
    * Route to the appropriate adjuster
    * Acknowledge to the claimant
    before routing them to adjuster
- The process beyond adjuster routing is out of scope
- 300 FNOL is average work load that is not sustainable and is constantly leading to work backlogs or overtime by specialist
- Customer dissatisfaction due to SLA breaches
- Error routing related re-work and issues reported from adjusters leading to increased operational costs


Assumption
- Normal working hours of each Specialists is 8hrs/day
- Wages per hour for each Specialists is 25$
- no. of adjusters
- When to route to which adjuster queue
- how to determine severity
- Different complexity types
- How to determine  ambiguous claims
- what is considered as high value threshold
- Due to Assignment to adjusters who lack context, often requires claimants to explain their situation again

### Document Overview

| File | Purpose | Read First? |
|------------------------|----------------------|--------------------------|
|problem-statement.md	 | Deliverable #1 — Problem statement & success metrics | |
|delegation-analysis.md	 | Deliverable #2 — Delegation analysis (three Week 1 levels) | |
|agent-specification.md	 | Deliverable #3 — Agent specification (the largest) | Main spec: entities, state machine, rules |
|validation-design.md	 | Deliverable #4 — Validation design | |
|assumptions-unknowns.md | Deliverable #5 — Assumptions & unknowns | |