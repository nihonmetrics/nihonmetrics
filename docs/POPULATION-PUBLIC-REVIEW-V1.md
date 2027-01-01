# Exact public review receipt (#13, coordinated with #16)

The [C / EN / JA review receipt](https://github.com/nihonmetrics/nihonmetrics/issues/13#issuecomment-8268956351)
is Rose-transcribed from the authenticated owner response “Ok confirm” at
2027-01-01 09:20:04 JST (2027-01-01T00:20:04Z), to the explicit question
“Have you personally reviewed the packet and can you approve C, English and
Japanese? Your confirmation is the only remaining human-review requirement.”
Rose had explained AI review could not substitute for actual human attestation.
The response confirms the exact delivered packet, not an independent peer/PR
review, a professional translation credential, or evidence of personally
computing the hashes or opening individual files.

C is bound to the exact manifest and semantic/staging pins in
`population_public_reviews.py`. The registry record SHA-256 is
`4c49c8855c4f35fdde122e7fdcc76360a5e5362d9aa47e0ba7a40881dba2ed3f`.
D is exactly the six EN and six JA display payloads whose digests appear in
that module and receipt, using the existing canonical review schema. The
unchanged staged semantic entry retains all original draft provenance; only
the verified display projection can be used. ZH/KO, other IDs, changed
wording, new versions, other source years and joins remain unapproved.
Current rights and plan decisions [A/B](POPULATION-TOTALS-REVIEW-V1.md) are
unchanged. C expires 2027-03-31 UTC, no later than A/B; this administrative
date also bounds public use of D via the existing quality and rights gates.

This change records actual scope only. It does not alter the public verifier,
publish a dataset, or include real observation values, raw sources, private
receipt identifiers or private review artifacts. Admission requires actual
unchanged private candidate verification, followed by protected domain PR and
hosted release verification. Website integration remains separate (#12).
