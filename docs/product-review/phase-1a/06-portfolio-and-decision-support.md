---
status: review
owner: project
updated: 2026-12-22
tags: [phase-1a, product-review]
---

# Capital, customers and risk

**Main conclusion.** The business already has most of the reports a small shop needs. The missing link is deciding what to do with the exceptions. A favourable aggregate can coexist with many individual shortfalls. Do not let a surplus on one customer's pledge offset a deficit on another when ranking work.

## The owner's 18 questions

Evidence in [browser usability audit](04-browser-usability-audit.md). Amounts below are fictional. B = browser, C = code, T = automated test, H = proposal.

|#|Question|Best existing answer → action|Gap or caution|
|---|---|---|---|
|1|How much lent?|B Business overview → period issues and payout → daybook. Two issued, ₹980 proceeds.|Issue principal, net payout and capital still deployed answer different questions.|
|2|Principal outstanding?|B Business → ₹8,54,63,000. Maturity profile reconciled to the rupee.|3,002 active includes a 20-row zero-due group here despite exclusion wording. Resolve scope before publishing an average.|
|3|Interest collected?|B period receipts, daybook and interest ageing → receipts.|Use actual and effective dates. Exclude voids, distinguish upfront deductions and renewal offsets.|
|4|Estimated interest outstanding?|B recorded ₹16,38,640, additional estimate unavailable in unassessed fixture. Use Loan health then dated payoff.|Never add incompatible populations or treat recorded as current settlement.|
|5|Metal held?|B Portfolio metrics → gold 14,596.2 g and silver 64,800 g pure → filtered collateral.|Measured custody can include funding lender and paid stock. Not a physical count.|
|6|Recoverable collateral?|B live trial vs saved eligible value → open loan.|Metal proxy only. Unresolved physical evidence, missing purity, age and sale costs matter. F01.|
|7|Principal covered?|B Live rate impact for recorded dues, C owner exposure report. H principal-only and per-loan gaps below.|No universal recovery guarantee.|
|8|Which loans now?|B health, overdue and owner exceptions. Check custody first.|Lists use different clocks and populations.|
|9|Who to contact?|B 2,066 overdue and 150 upcoming → borrower. C notices and ageing.|No demonstrated single list combining recent contact, overdue amount, evidence quality and shortfall.|
|10|What if prices fall?|B five price pairs, thresholds and loan drill-down below.|Manual absolute prices. No need for a new chart suite.|
|11|How much more to lend?|C existing applied lending limit, article allocation and payout preview. B review top-up before confirmation.|Show conservative additional capacity only when all checks are satisfied.|
|12|Exposure to one borrower?|B Borrower → Loans → ₹79,500 principal, ₹82,300 total, four active. Concentration ranks 851 identities and links to statements.|Identity grouping is not household grouping. Compare like-for-like agreement and interest bases.|
|13|Overdue or approaching maturity?|B Maturity profile, overdue, upcoming → ticket.|Maturity and assessment DPD differ. Numbers below.|
|14|Which packets should exist?|B Vault → held, exact ticket, frozen list → packet.|3,002 packets vs 3,602 articles. A count can continue while stock moves.|
|15|Missing, misplaced, paid awaiting pickup?|B 20 paid and held, 3,001 unplaced. V1–V3 show missing, resolution and duplicate handling.|An original Missing result persists after resolution. Distinguish unresolved from recorded.|
|16|Today's issues and recoveries?|B Today → loan daybook → source. ₹980 proceeds and zero receipts in scale case.|Incomplete synthetic history. No till balance.|
|17|Performance over time?|B period controls, monthly statement preparation, interest ageing. C period yield and year grouping.|Average daily principal requires reconciled history. No expenses or profit.|
|18|Mistakes?|B Owner exceptions → source, corrections, integrity report and vault discrepancies.|Recording date differs from backdated business date. No single all-purpose exception count.|

## Price experiment

B · [Live rate impact](evidence/second-shock25.png) with gold ₹8,000/g, silver ₹100/g. Compared both metals together and set LTV above 100%. The summary remains for all comparable loans. The table filters the loans. 2,982 of 3,002 included, 20 settled excluded. With no effective policy, zero comparable and ₹8,54,63,000 known principal explicitly excluded. Do not mistake exclusion for safety.

Independent reconstruction from the fixture in [browser usability audit](04-browser-usability-audit.md), independent of the UI calculation. For each eligible item take net grams × purity fraction × applicable trial price. Sum per loan. Let P be principal, D recorded total due and V metal value. Portfolio ratios are ΣP/ΣV and ΣD/ΣV. Count strict D > V. Principal exposed is ΣP on those loans. Deficit is Σmax(D−V,0). The first two service tickets each add ₹520 due on ₹64,800. Base D = ₹8,71,01,640, V = ₹12,24,28,800. Use this to reproduce the **current** result, including the known custody flaw. No recovery haircut or accrued-interest estimate is implied.

|Fall|Gold / silver ₹ per g|UI D/V|UI higher band|Calculated P/V|D > V loans|Principal on those loans ₹|Deficit ₹|
|---|---|---:|---:|---:|---:|---:|---:|
|0%|8,000 / 100|71.14%|0|69.81%|1,043|4,01,55,500|1,70,59,700|
|5%|7,600 / 95|74.89%|241|73.48%|1,043|4,01,55,500|1,82,39,780|
|10%|7,200 / 90|79.05%|439|77.56%|1,192|4,61,04,500|1,96,65,140|
|15%|6,800 / 85|83.70%|447|82.13%|1,341|5,16,81,500|2,13,47,680|
|20%|6,400 / 80|88.93%|447|87.26%|1,341|5,16,81,500|2,31,71,440|
|25%|6,000 / 75|94.86%|589|93.08%|1,483|5,62,89,500|2,51,04,200|

All six weighted ratios matched displayed rounding. Higher-band moves and uncovered loans are different measures. At −25%, 1,469 fell short on principal alone versus 1,483 on dues. Gold-only recorded dues ₹6,82,32,540 on ₹11,59,92,000 and silver-only ₹1,88,69,100 on ₹64,36,800 explain why the average masks risk. This deliberately stressed mix is not an estimate of the owner's book. Individual check ZZ00116 had ₹45,800 due on 72 pure silver grams. At ₹100/g and ₹75/g the UI gave 636.11% and 848.15%. Break-even for these dues is about ₹636.11/g before costs. For mixed metals hold the other price explicit or omit a single break-even figure.

C · [Rate impact](../../../apps/tenant_apps/loans/selectors/rate_impact.py) uses recorded total due and current calculated prices. It skips settled balances, unsupported appraisal methods and unusable evidence. Saved risk uses its own freshness and economic exposure. [Owner reports](../../../apps/tenant_apps/loans/selectors/owner_reports.py) expose recorded, pending and historical information separately. Do not reinterpret the owner’s original agreement when monitoring changes.

### Highest-value decisions

- **Recovery today.** First resolve custody conflicts through the owner. Separately rank evidenced shortfalls by rupee gap, then overdue principal, then oldest due. Unknowns need an evidence queue. Group by Party, show the last recorded receipt, latest reminder and next action. No automatic escalation or contacting anyone. The maturity buckets were 154 at 1–30 days, 298 at 31–90, 437 at 91–180 and 1,177 beyond 180. Summed overdue principal ₹5,93,64,500.  Unassessed DPD is not contradictory evidence of zero overdue.
- **At pledge.** Reuse the [existing entry summary](../../../templates/loans/pawn/_draft_amounts.html). Show eligible value, proposed principal, applied limit, monthly interest, net payout and current borrower principal together. Remaining policy room is the positive difference between the authoritative permitted principal and proposed or carried principal, after item constraints. Show excess separately. Distinguish collateral cushion V−D from policy room. No suggestion if stale, missing, disputed, ineligible or ambiguous. A hint must never authorize payout.
- **Customer concentration.** The largest sample row had four loans, ₹1,60,000 principal and 0.19% share. Start from existing statement links. Add an overdue and unsupported-value count there before considering behavioural scoring. Show mixed and unvalued loans separately. Renewal frequency needs linked predecessor history, not duplicate disbursements.

### Metric admission test

Only the following changes to decision surfaces are proposed. Each reuses existing destinations. Frequency is a hypothesis for owner validation.

|Question / frequency|Decision → action and drill-down|Evidence rule|Cost and justification|
|---|---|---|---|
|What is outstanding and what moved today? Daily|Check principal, today's payout, principal recovered, collected interest → Business, Today and daybook sources.|Same scope and date, show incompleteness and offsets. Net movement only if reconcilable.|Small if links and existing figures, skip heavy totals on Home.|
|Which pledges need physical review? Each handover|Stop or investigate → unresolved observations, paid-held tickets, stock.|Distinct packet and article counts, current blockers, movement check.|Medium. Prevents unsafe handover and inflated collateral confidence.|
|Can I trust the risk numbers? Each review|Refresh evidence or inspect overdue → assessment status, dated prices and maturity rows.|Always give eligible/total and excluded principal, separate stale from absent.|Small presentation change. Suppresses false reassurance.|
|Whom should I call? Daily|Review highest gap, overdue, due soon or no recent payment → ticket, Party, prior reminder.|Current comparable data only. Dates unknown remain unknown. No invented priority score.|Medium. Reuse tables and contact history. Start with filtered links.|
|What if prices drop? Weekly or after movement|Change gold or silver independently → affected loans and deficit list.|Show base and trial, P/V versus D/V, matched denominator, excluded rows and freshness.|Small presets, medium matched aggregation. No permanent chart.|
|Can I lend more to this borrower? Each issue|Review room, interest and existing exposure → pledge rows and borrower loans.|Respect saved terms, permissions and item limits.|Small grouping first. Medium only for validated missing calculations.|
|Is exposure concentrated or performance changing? Monthly|Open existing concentration, ageing, monthly activity and daybook → borrower statement or transactions.|Withhold shares with incomplete denominator. No profit or cash balance inference.|Links first. Defer average duration, redemption trends and growth charts until cohort history reconciles.|

### Interest decision before rollout

T1 passed [current interest tests](../../../apps/tenant_apps/loans/tests/test_current_state_interest.py). ₹50,000 at 1% produced ₹500 through 10 February. With principal reduced to ₹40,000, the next two periods produced ₹800. A fixed-original-base agreement would instead give ₹1,000 over those two periods. This ₹200 delta is a contract question, not evidence of an incorrect customer receipt. The [documented example](../../domain/pawn-mvp-workflows.md) keeps the open period's item base and reduces the next period. The 31 January to 9 February ₹1,000 at 3% test gives ₹30 full month, ₹15 slab, ₹14 started weeks, ₹10 actual days, or ₹30 with first-month minimum. Confirm saved convention, advance, dates, allocation and rounding against owner examples. Preserve existing terms and do not recalculate historical documents by default.
