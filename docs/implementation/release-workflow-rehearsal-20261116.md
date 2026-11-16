---
status: verified-locally
owner: operations
updated: 2026-11-16
tags: [release, artifacts, rehearsal, recovery, costs]
---

# Close release verification before further simplification

The owner prioritizes the remaining release-tool compatibility correction and a
local end-to-end rehearsal. The loan increment is preserved at `d1d4a808`; it is
not published or deployed. Use the existing checkout and batched publication.

The old artifact profile `/1` incorrectly recorded the builder's inspected engine
ID as its image config digest, then required the same value on the target. Docker
can expose a reachable OCI index or manifest ID instead. New profile `/2` derives
the config digest from archive bytes, verifies descriptor sizes/hashes and ordered
uncompressed layer DiffIDs, and separately records builder/target engine IDs.
Known graph identities must have the same source label, platform and ordered
layers. When an engine creates a new index during import, stream an export of
that exact target ID and compare its complete raw config hash and ordered DiffIDs.
This adds no second disk archive or recompression. Builder engine IDs are recorded
producer metadata, not portable config digests. Matching labels/layers alone cannot
establish the complete runtime configuration.

The parser reads the Docker save archive without extracting paths. It accepts
traditional Docker saves and their OCI graph form, bounded to one linux/amd64
image without attestations. Ambiguous roots, unsupported media, wrong source or
platform, unsafe/duplicate/link members, missing/tampered/reordered layers and
descriptor mismatches fail before load. Build disables attestations and explicitly
saves/loads linux/amd64. Docker API 1.48 or later is required for those flags.
Occupied build/load references cannot be overwritten. `/1` artifacts remain old
build evidence and require new verification; they are not silently relabelled `/2`.
Host preflight accepts either metadata version only to calculate staging reserve;
it still asserts no artifact/CI acceptance or deployment.

Twenty-three artifact/preflight tests pass on Windows and native Linux, including
an engine-normalized ID absent from the input graph and rejection of a changed
runtime config with matching labels/layers. A real save of the existing
accepted-main local image (`5923d971`, config `634339b345c3`) passes the new parser:
eight layers, OCI plus Docker metadata, 203,335,122 compressed bytes. This validates
real archive compatibility; it does not establish a new application release.
The standalone bundle has Python 3.11 syntax coverage and uses stdlib APIs only;
the current production host actually runs Python 3.14.4, Docker 29.8.1 / API 1.56.
A preliminary portability check detects 3.14-only formatting of a redundant
exception tuple. A single `ValueError` handler covers both JSON and Unicode decode
errors, and the final syntax guard passes. This is a portability correction, not
a claim that the current production interpreter rejected the original syntax.

## Completed local rehearsal

Build once from committed application source `892379d5538c4a4738d339245b40362c1d38e664`.
The image config is `70b3457b2cd1f41930dbb56a22a7c5989a33893dd083abcb29d6dffec42a8cca`,
virtual size 444,140,304 bytes; transport is 203,469,501 bytes, SHA-256
`efd807f315f0c3b9a9c99b9ae9e3b4f8b079f7f6fdb41224746ae23ef93e9e41`.
The later host-tool normalization correction changes no runtime build-allowlist
input. Keep tool source and selected application/image identities distinct.

- Transport copy/hash/graph verification passes. Remove only the unused new local
  image by its sole task tag, then load it afresh from that verified copy and restore
  its task tag. No pre-existing image/tag/container is removed. This proves actual
  import without relying on the builder's already-present image.
- Apply the baseline schema through owner-only migration settings in the existing
  disposable tmpfs PostgreSQL cluster. Seed two fictional Workspaces and both active
  loans and unfinished drafts. Candidate migration plan is empty; no migration file
  differs from deployed source `22bf77a2`. No business database is migrated.
- Baseline, candidate and independently restored candidate start at UID 10001 with
  restricted database credentials and no owner/migration environment. Own-Workspace
  reads succeed; foreign/no-context Party reads are hidden. Authenticated loan pages,
  login and version-appropriate static HTTP requests return 200. Runtime with owner
  credentials is rejected by `tenancy.E020`.
- Candidate records a draft directly, retries without a second payout and reverses
  the previous native payout to numbered DRAFT. The original event hash stays exact.
  Canonical principal, loan number and source relations remain correct. On the
  independent restored database, the restricted HTTP path issues a ticket, reverses
  that synthetic payout, retrieves byte-identical issued bytes, and refuses fresh
  fixed rendering while DRAFT. Issue count does not increase on retrieval.
- Encrypt the synthetic post-promotion full dump, copy and hash-check its ciphertext,
  decrypt locally and compare plaintext SHA-256 before independent native restore.
  All 459 table/sequence fingerprint entries match before further probe writes.
  No private key or dump is uploaded. This local transport is not an R2 upload test;
  actual production encryption/R2 readback/retention is verified separately.
- Both the accepted-main baseline `5923d971` / `634339b345c3` and the retained
  deployed-source image `22bf77a2` / `590239d22d9a` read the post-change database under
  restricted credentials, preserving new activity without a database rewind. Each
  uses its matching static collection. All 64 installed package versions match
  between candidate and both older images. The first deployed-source probe asks
  for a newer JS asset absent from that release; its diagnostic is retained and
  the corrected version-specific static probe passes. This is not a green first run.
- The unknown-ID fallback is also exercised with a real local streaming export;
  config/layer binding passes without a second disk archive. Builder/target engine
  changes are fixture-tested; a second real daemon is not used.

## Production boundary and handoff

The naturally scheduled 09:30 IST backup completes successfully. At 09:33 IST,
local/verified remote point `20261116T040003Z` matches; backup health OK, verified
HTTPS 200, ten recent complete receipt cycles, restricted role, unchanged five
service identities and zero new web OOM kills pass. Next backup is 13:30 IST.

Automatic approval review rejects an optional live image-export probe over
possible data egress. It is not executed or bypassed. The safer metadata-only
check returns only current image ID/revision/ordered layer hashes; it passes with
zero server image exports, loads or archive files. Production index `e4b32e6f2ee0`
differs from retained local config `590239d22d9a`; all nine ordered layer hashes
match. Full current raw production config is not newly exported or verified here;
its earlier accepted binding remains historical evidence. Do not claim a new live
target-export proof.

The rehearsal is local and synthetic. It does not exercise production promotion,
DNS/TLS configuration changes, provider sends or real customer workload. Stage
both `scripts/release_artifact.py` and `scripts/image_archive.py` from the selected
accepted tool revision before target verification; neither needs Git, Django or
production credentials for `verify`. Source acceptance/required CI, artifact
acceptance and production deployment remain separate. No push, PR, hosted CI or
production app replacement occurs. Cleanup and retained artifact receipts are
recorded in Status; private aggregate evidence stays under the dated local Temp
task folder. Preserve current recovery resources and the owner key.

Final tool checkpoint `5be0c24f` passes standalone Linux verification from only
the two committed files, without a checkout or credentials, against the same
canonical archive. The test database/container and private credentials are then
removed through exact identity/label guards. Ten exact temporary rehearsal files
expire (417,388,746 bytes); retain the one canonical candidate archive/image and
small proof records. No unrelated image, volume or database is removed.

Sources: [OCI image layout](https://github.com/opencontainers/image-spec/blob/main/image-layout.md),
[OCI config and DiffIDs](https://github.com/opencontainers/image-spec/blob/main/config.md),
[Docker save](https://docs.docker.com/reference/cli/docker/image/save/) and
[Docker load](https://docs.docker.com/reference/cli/docker/image/load/).
