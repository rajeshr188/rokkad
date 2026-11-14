# ADR 0001: standalone native Android prototype

Date: 2026-11-08. Status: selected direction for this rebuild.

Owner explicitly selected independent prototypes and Kotlin + Jetpack Compose.
Choose local Room persistence, Kotlin exact calculations and one app module with
clear UI/domain/data responsibilities. Android has no Django/API dependency and
must work in airplane mode. Use pawn-prototype/1.0 and shared golden examples.

Consequences: rules are implemented independently in Python/Kotlin; examples make
drift visible without shared runtime code. Local operator attribution is not remote
authentication, and no server RLS/tamper-resistance equivalence is claimed.
No sync, cloud/provider integration or real customer data in this prototype.

Integration, actual contract profiles and real-data security require separately
selected ADRs. This decision does not change maintained Rokkad architecture.
