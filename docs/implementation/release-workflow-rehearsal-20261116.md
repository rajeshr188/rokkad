---
status: local-verification-in-progress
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
The target ID must belong to the verified graph and have the same source label,
platform and ordered layers. Matching labels alone cannot establish identity.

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

Twenty local artifact/preflight tests pass. A real save of the existing
accepted-main local image (`5923d971`, config `634339b345c3`) passes the new parser:
eight layers, OCI plus Docker metadata, 203,335,122 compressed bytes. This validates
real archive compatibility; it does not establish a new application release.

Next, commit the corrected tooling, build one exact committed candidate outside
production, transport/verify/load its same bytes, exercise restricted startup,
static and synthetic loan behavior, and rehearse database recovery/compatible
rollback. Record actual results and cleanup here. No production app replacement,
business database migration, push, PR or hosted CI is authorized by this rehearsal.

Sources: [OCI image layout](https://github.com/opencontainers/image-spec/blob/main/image-layout.md),
[OCI config and DiffIDs](https://github.com/opencontainers/image-spec/blob/main/config.md),
[Docker save](https://docs.docker.com/reference/cli/docker/image/save/) and
[Docker load](https://docs.docker.com/reference/cli/docker/image/load/).
