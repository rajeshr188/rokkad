# Paste this into the Android agent session

You are implementing a standalone native Android loan-management prototype from
this self-contained specification. Deliver working software through P5, not only
a plan, fake screens or an in-memory sample.

Read AGENTS.md and its required documents, inspect the actual repository and ensure
you are in a new isolated project. If opened inside maintained Rokkad, first copy
this packet's contents into a new empty authorized project. Do not modify that
existing application or reuse its customer data/secrets.

Use Kotlin, Jetpack Compose, Material 3, ViewModels and Room. Android owns its
calculations, transactions and local book. It must work in airplane mode. Do not
add a Django API, Retrofit, Firebase, remote auth or synchronization. Use the same
pawn-prototype/1.0 rules/examples as the independent web experiment.

Start P0 by pinning a compatible stable Android toolchain, creating a real Gradle
project and Room shell, and testing every JSON calculation case in pure Kotlin.
Then finish P1 draft -> payout -> settlement -> physical return before expanding
partial servicing, operating queues or risk. Continue through P5 in ROADMAP order.

Keep command UUIDs and results persistent so rotation, recreation, process death
and repeated taps cannot create duplicate money/custody facts. Expose Room state
through repositories/ViewModels; composables only render state and send actions.
Use exact BigDecimal/scaled-integer/rational arithmetic, never Double.

Update STATUS with acceptance IDs, exact checks, screenshot/device evidence and
next tasks each slice. Keep setup, roadmap, future work, architecture and user
guidance accurate. Make ordinary reversible choices; clarify only consequential
scope/domain/privacy/destructive ambiguity. Deliver source, debug APK with checksum,
test evidence, synthetic demo, local backup/restore and new-developer instructions.
No production/Play publication and no claim of secure multiuser authority.
