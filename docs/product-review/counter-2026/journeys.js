const journeys = [
  [
    "Today",
    "Counter",
    "Open tickets,Review prices,Paid in vault",
    "Search register:1,New loan:3,Review pickups:11,Portfolio risk:19,All tasks:29",
    "Keep money collected and packets returned separate."
  ],
  [
    "Pledge register",
    "Loans",
    "Ticket and register,Borrower or code,Recorded due,Packet status",
    "Open ticket:2,New loan:3,Bulk settlement:12,No matches:34",
    "Filter by register, date and custody. Open one verified match."
  ],
  [
    "Ticket details",
    "Loans",
    "Principal left,Interest recorded,Packet and location,Agreement basis",
    "Record payment:6,Review payoff:8,Documents:15,More actions:30",
    "Recorded due is different from a dated payoff."
  ],
  [
    "New loan",
    "Loans",
    "Borrower,Register and date,Article and purity,Net weight,Principal",
    "Review payout:4,Find borrower:16,Check errors:35",
    "Check gross weight, deductions and selected register before review."
  ],
  [
    "Review payout",
    "Loans",
    "Principal,Deductions,Net payout,Interest basis,Article summary",
    "Confirm issue:5,Edit entry:3,Stale review:36",
    "Issue once. A number is assigned only when saved."
  ],
  [
    "Loan recorded",
    "Loans",
    "Ticket number,Original agreement,Packet label",
    "Print ticket:15,View ticket:2,Another loan:3",
    "Reopen saved evidence if printing fails."
  ],
  [
    "Record payment",
    "Payments",
    "Effective date,Paid by,Principal paid,Interest paid,Balance after",
    "Review payment:7,Excess amount:35,Cancel:2",
    "For interest only leave principal unchanged."
  ],
  [
    "Payment review",
    "Payments",
    "Opening principal,Principal applied,Interest applied,Remaining principal",
    "Save payment:37,Edit payment:6",
    "Check allocation against the saved agreement."
  ],
  [
    "Dated payoff",
    "Settlement",
    "Payoff date,Principal,Interest and charges,Amount to collect",
    "Return now:9,Keep in vault:10,Review hold:38",
    "Choose what actually happens to the whole packet."
  ],
  [
    "Return whole packet",
    "Custody",
    "Verify recipient,Match ticket,Match packet and location,Confirm actual handover",
    "Confirm both:13,Keep in vault:10,Exception:38",
    "Collect and release only after checking every item."
  ],
  [
    "Collect without return",
    "Settlement",
    "Money received,Balance after payment,Packet retained",
    "Record paid held:11,Go back:8",
    "This records payment only. Keep the packet in custody."
  ],
  [
    "Paid in vault",
    "Custody",
    "Paid ticket,Recipient,Packet location,No payment due",
    "Review pickup:39,Register:1",
    "Do not collect again. Match the whole packet before return."
  ],
  [
    "Bulk settlement",
    "Settlement",
    "Selected tickets,Ready for return,Payment only,Holds and differences",
    "Review rows:40,Combined payment:41,Back:1",
    "Review each ticket independently. Clear duplicate selections."
  ],
  [
    "Release recorded",
    "Custody",
    "Closed ticket,Payment receipt,Release evidence",
    "Print Form H:15,Register:1,Review mistake:14",
    "The payment receipt and physical release are separate evidence."
  ],
  [
    "Correct a mistake",
    "Controls",
    "Original event,Proposed change,Reason,Authorised reviewer",
    "Review change:42,Cancel:2",
    "Keep the original evidence and actor history."
  ],
  [
    "Documents and history",
    "Printing",
    "Preview without issue,Print current ticket,Saved versions,Form H and receipts",
    "Preview copy:43,Print setup:25,Back to ticket:2",
    "Reprint a saved copy without repeating the payout."
  ],
  [
    "Borrowers",
    "Directory",
    "Search name or code,Masked phone,Possible matches",
    "Open profile:17,Add borrower:18,No matches:34",
    "A phone number alone is insufficient identification."
  ],
  [
    "Borrower profile",
    "Directory",
    "Identity and contacts,Active pledges,Statements,Contact history",
    "New pledge:3,Follow up:21,View ticket:2",
    "Check identity before selecting the borrower."
  ],
  [
    "Add borrower",
    "Directory",
    "Display name,Phone and address,Identity evidence,Photograph",
    "Save profile:17,Check duplicates:16",
    "Preserve valid entries when a photo upload fails."
  ],
  [
    "Portfolio risk",
    "Monitoring",
    "Assessed coverage,Above limit,Missing evidence,Overdue,Prices as of",
    "Review ticket:2,Update rates:20,Follow up:21,Unassessed:38",
    "Exclude disputed security. Keep the outstanding debt visible."
  ],
  [
    "Buying prices",
    "Valuation",
    "Metal and purity,Source and time,Buying rate,Trial impact",
    "Review prices:44,Cancel:19",
    "A trial price must never update recorded rates."
  ],
  [
    "Follow up",
    "Borrowers",
    "Recipient and consent,Channel,Message preview,Next contact",
    "Review reminder:45,Contact history:17",
    "Opening a dialler or messaging app does not prove delivery."
  ],
  [
    "Vault storage",
    "Vault",
    "Packet search,Zone and location,Sealed group,Movement history",
    "Place packet:46,Stock check:23,Pickups:11",
    "Keep placement separate from physical verification."
  ],
  [
    "Stock verification",
    "Vault",
    "Open session,Frozen scope,Assigned zone,Outstanding restrictions",
    "Blind scan:47,Review count:48,Storage:22",
    "Blind counters see scanner input only."
  ],
  [
    "Reports",
    "Books",
    "Operational balances,Daybook and maturity,Form E pledge book,Form G sale review",
    "Open Form E:49,Review Form G:50,Export:51",
    "These operational figures do not establish cash on hand or profit."
  ],
  [
    "Ticket printing",
    "Settings",
    "Effective register,Paired A4 landscape,Separate A5 portrait,Copy alignment",
    "Test print:43,Settings:26",
    "Retain register overrides and separate offsets for each A5 copy."
  ],
  [
    "Settings",
    "Business",
    "Licence and registers,Lending defaults,Team and access,Language and billing",
    "Numbering:27,Printing:25,Business data:28,Team access:52,Loan defaults:53",
    "New defaults must leave existing agreements unchanged."
  ],
  [
    "Register numbering",
    "Settings",
    "Licence,Register,Chronology,Gaps and reservations",
    "Review setup:53,Back:26",
    "A preview does not reserve a ticket number."
  ],
  [
    "Business data",
    "Recovery",
    "Workbook exchange,Encrypted copy,Import preview,Recovery evidence",
    "Export:51,Restore preview:54,Settings:26",
    "Keep original files and signing keys available."
  ],
  [
    "All tasks",
    "Counter",
    "Counter work,Stock and risk,Administration",
    "Borrowers:16,Vault:22,Reports:24,Settings:26,Change shop:32",
    "Only show authorised destinations for the selected shop."
  ],
  [
    "Ticket actions",
    "Loans",
    "Agreement,History,Custody restrictions",
    "Renew:31,Correct:14,Historical record:38,Ticket:2",
    "Use a linked successor for retained security."
  ],
  [
    "Renewal",
    "Loans",
    "Old balance,Successor terms,Cash difference,Retained security",
    "Review renewal:55,Cancel:2",
    "Keep both tickets linked. No individual article return."
  ],
  [
    "Choose workspace",
    "Access",
    "Selected business,Your role,Access and subscription",
    "Open shop:0,First setup:33,Restricted:56",
    "Clear previous searches when changing shop."
  ],
  [
    "Set up shop",
    "Onboarding",
    "Business and licence,Register,Loan defaults,Sample ticket",
    "Set numbering:27,Test printing:25,Open today:0",
    "Finish required setup before issuing the first ticket."
  ],
  [
    "No matches",
    "Search",
    "Query,Selected filters,Search scope",
    "Clear filters:1,Find borrower:16",
    "Check spelling and register before creating another borrower."
  ],
  [
    "Check the amount",
    "Validation",
    "First invalid field,Amount exceeds limit,Retained inputs",
    "Edit payment:6,Edit loan:3",
    "Focus the error summary and link to the affected field."
  ],
  [
    "Review has changed",
    "Recovery",
    "Prior revision,Latest revision,Changed terms",
    "Refresh review:4,Find saved ticket:1",
    "Check for a completed save before trying again."
  ],
  [
    "Payment saved",
    "Payments",
    "Receipt,Remaining balance,Packet still held",
    "Ticket:2,Correct payment:14,Receipt:15",
    "A partial payment does not authorise a return."
  ],
  [
    "Evidence required",
    "Review",
    "Missing terms,Historical dates,Disputed custody,Authority required",
    "Inspect history:15,Return to ticket:2",
    "Unknown is not zero. Resolve conflicting evidence before continuing."
  ],
  [
    "Confirm pickup",
    "Custody",
    "No collection,Recipient checked,Packet matched,Physical return",
    "Record pickup:13,Cancel:11",
    "Release only. Do not record another payment."
  ],
  [
    "Review selected rows",
    "Settlement",
    "Ready rows,Payment only rows,Excluded holds,Actual total",
    "Save eligible:57,Edit rows:12",
    "Any change resets confirmation. Recheck release numbering."
  ],
  [
    "Combined payment",
    "Settlement",
    "Shared reference,Amount received,Allocation by ticket",
    "Review allocation:40,Cancel:1",
    "Preserve one source reference and verify the allocation sum."
  ],
  [
    "Review correction",
    "Controls",
    "Before and after,Reason,Retained original,Replacement evidence",
    "Confirm correction:15,Edit reason:14",
    "Use the authorised correction workflow. Never overwrite evidence."
  ],
  [
    "Print preview",
    "Printing",
    "Original and duplicate,Page size,Contact fitting,Alignment",
    "Return to copies:15,Adjust setup:25",
    "Verify both copies on the intended physical stationery."
  ],
  [
    "Confirm rates",
    "Valuation",
    "Previous rate,Proposed rate,Affected coverage",
    "Save and refresh:19,Edit rates:20",
    "Refresh stale assessments before relying on a ranking."
  ],
  [
    "Reminder review",
    "Follow up",
    "Selected recipient,Permitted channel,Notice text,Delivery status",
    "Log handover:17,Edit:21",
    "Record actual contact separately from device handover."
  ],
  [
    "Move packet",
    "Vault",
    "Current location,Destination,Group seal,Reason",
    "Confirm placement:22,Count variance:48",
    "Respect active count restrictions."
  ],
  [
    "Blind count",
    "Verification",
    "Scan packet,Scan result,Next scan",
    "Finish assignment:48,Pause:23",
    "Hide expected stock and totals from blind counters."
  ],
  [
    "Count review",
    "Verification",
    "Missing and damaged,Recount requests,Open restrictions,Signature",
    "Recount:23,Review signature:58",
    "Only authorised reviewers can inspect variances and sign."
  ],
  [
    "Form E pledge book",
    "Reports",
    "Date range,Register,Same day pawner evidence,Source supplements",
    "Scoped export:51,Reports:24",
    "Retain paged viewing and matching PDF and Excel supplements."
  ],
  [
    "Form G sale review",
    "Reports",
    "Completed sale,Outstanding particulars,Signed source records",
    "Review source:15,Reports:24",
    "Obtain required external signed evidence before completion."
  ],
  [
    "Export scope",
    "Business data",
    "Format and date range,Included records,Estimated size",
    "Review output:24,Business data:28",
    "Use scoped exports during busy periods. Protect private files."
  ],
  [
    "Team and access",
    "Settings",
    "Members,Roles and invitations,Ownership and billing",
    "Settings:26,Restricted:56",
    "Keep at least one valid owner and recheck permissions."
  ],
  [
    "Lending defaults",
    "Settings",
    "Outstanding or original basis,Fees and rounding,Licence overrides,Effective scope",
    "Review settings:26,Sample ticket:25",
    "The agreement basis is set at business scope for new loans."
  ],
  [
    "Isolated recovery",
    "Business data",
    "Compatible reader,Signing keys,Unfinished counts,Reconciliation",
    "Review receipt:59,Cancel:28",
    "Stop on missing keys or unresolved counts. Keep the source intact."
  ],
  [
    "Confirm renewal",
    "Loans",
    "Old ticket,New terms,Net difference,Linked packet",
    "Create successor:5,Edit terms:31",
    "Review the linked evidence before confirmation."
  ],
  [
    "Access restricted",
    "Workspace",
    "Membership required,Write access unavailable,Administrator contact",
    "Change shop:32",
    "Do not expose prior shop data or financial totals."
  ],
  [
    "Batch result",
    "Settlement",
    "Saved rows,Payment only,Unresolved tickets,Receipt references",
    "Remaining rows:12,Pickups:11",
    "Reload remaining IDs before retrying an interrupted batch."
  ],
  [
    "Sign count",
    "Verification",
    "Frozen snapshot,Resolved evidence,Signer,Completion time",
    "Finish count:23,Return to review:48",
    "Keep signed source evidence and identity mapping."
  ],
  [
    "Recovery receipt",
    "Business data",
    "Source and target,Matched totals,Files and signatures,Outstanding exceptions",
    "Business data:28",
    "Validate restored records before accepting the recovered shop."
  ]
];
