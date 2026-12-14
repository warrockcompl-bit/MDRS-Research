> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.34 — public release catalog evidence

## New evidence, 2026-11-29
Public catalog responses were obtained through TinyFish after web access failed and local curl reported DNS resolution failure. The extracted text is preserved in `catalog_snapshot_v034.json`, with provenance. The text is not a byte-exact HTTP response and does not have a verified original SHA-256, ETag or Last-Modified value.

- Score: `no; v1.01; v1.02;`
- Legend: `no; v1.09; v1.11; v1.13; v1.15; v1.17;`

The meaning of `no` is not established. Preserve the version identifiers exactly as returned; do not normalize them to decimal numbers or infer the newest supported version from their order alone.

Both official updater EXEs have relocation-backed MOV instruction operands for seven strings each: server root, family path, catalog path, separate software directory fragment, valid program versions filename, version-change callback, download-finished callback. These references are recorded in `nokta_catalog_v034.json`, together with input hashes. Manual objdump inspection confirms path-string construction and assignment to separate object fields in both binaries. Callback strings are used in signal/slot connection setup; this is not a confirmed runtime HTTP trace. Directory fragments do not establish the exact concatenation or filename for any firmware payload.

Four public directory listing attempts (family directory and family + separate software directory fragment for each model) returned HTTP 403. This does not establish whether individual firmware files are available or whether any authenticated access is needed. No guessed URLs, authentication circumvention, binary payload download, or device communication performed.

## Reproduction
`python nokta_catalog_audit.py /mnt/data -o nokta_catalog_v034.json`

Tests: `python -m unittest test_nokta_catalog_audit test_nokta_family_audit test_catalog_trace` — 24 passed (10 new, 14 related existing). Both actual supplied EXEs audited successfully, 7/7 relocation-backed path/callback references each. All prior modules retained.

## Next research gate
Obtain exact firmware URLs from the vendor's normal update workflow or prove the public URL construction from the original code. Acquire original payload bytes and record SHA-256 before comparing actual images. Until then, the seven entries are release labels, not seven acquired firmware files. No conversion or firmware decryption demonstrated.
