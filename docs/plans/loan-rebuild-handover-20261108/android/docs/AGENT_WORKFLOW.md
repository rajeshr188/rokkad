# AI development workflow and documentation contract

Read AGENTS.md first. This pack specifies an unstarted application. Copy its
contents into a new empty project outside maintained Rokkad; build there.
Local development/verification through P5 is the task. No production data,
provider calls, deployments, publications or unrelated cleanup are implied.

## Each session

1. Read memory, STATUS and ROADMAP; inspect actual files and uncommitted changes.
2. Select the earliest incomplete prerequisite. Write a bounded active task and
   acceptance IDs in STATUS. Keep one active slice per agent.
3. Inspect existing models, commands, readers, screens/routes and relevant tests.
4. Deliver a persisted vertical slice and appropriate failure states.
5. Run checks for changed financial/security/lifecycle boundaries and visually
   inspect changed journeys. Fix failures without weakening assertions.
6. Update setup/user docs, STATUS, roadmap and stable memory. Record consequential
   architecture changes in docs/adr. Continue to the next slice when possible.
7. On stopping leave exact reproduction/check commands and next 1-3 actions.

Choose ordinary reversible implementation details. Ask only about ambiguity that
changes financial meaning, independence, destructive behavior, privacy or scope.
New ideas go to FUTURE_WORK; do not implement them opportunistically.

## Evidence and definitions

Separate implemented, tested, visually reviewed, packaged, user-accepted and deployed.
Never report a screenshot, mock, local build or planned command as proof of another
state. Record failed/unavailable tests honestly and finish independent work. Do not
delete meaningful assertions or bypass ownership/reversal rules to pass tests.

Commands/services own writes; UI displays/requests operations. Reuse ordinary
platform patterns. Avoid universal repositories, workflow engines, plugin systems,
microservices and unnecessary modules. Keep changes cohesive. Preserve unrelated
work and existing evidence; no forced reset, broad cleanup or destructive migration.

## Documents and end-of-session handover

README: entry point. DEV_SETUP: commands actually verified. DOMAIN: behavior.
UX: journeys. ARCHITECTURE: responsibilities. ROADMAP: ordered milestones.
STATUS: present checkpoint/risks/next action. FUTURE_WORK: unselected extensions.
AGENT_MEMORY: durable decisions only. docs/adr: meaningful decisions.
docs/implementation: substantial acceptance records; avoid daily-log sprawl.

STATUS must retain source identity/dirty work, active task, completed behavior,
changed entry points, exact commands/results, screenshots/artifact paths, defects,
environment blockers, open decisions and next actions. Include acceptance IDs.
Keep dates YYYY-MM-DD. Do not invent percentages, delivery dates or test results.

At P5 supply a concise USER_GUIDE, demo script, fresh setup/recovery record and
review artifact. Document known unsupported actions where users encounter them.
