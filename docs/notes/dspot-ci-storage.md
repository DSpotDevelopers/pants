# DSpot CI storage

The DSpot build and nightly workflows use the fleet's Garage service, not
GitHub Actions artifacts or caches. The release build and its contents are
unchanged. Native executables keep their modes in the transfer archive.

The existing service is `services/ci-artifacts` in fleet-platform:

- Bucket `ci-artifacts`, endpoint `http://dspot-ci-artifacts:3900`, region `dspot`.
  Runners reach the gateway over the tailnet; the runner image resolves its name
  through the host's Tailscale peer lookup.
- Writer credentials are mastered at `DSPOT/fleet/ci-artifacts-writer`, fields
  `access_key_id` and `secret_access_key`. The runner must supply these through
  its secret handoff as `CI_ARTIFACTS_S3_ACCESS_KEY_ID` and
  `CI_ARTIFACTS_S3_SECRET_ACCESS_KEY`. No credential is declared in workflow YAML.
  Missing credentials refuse the operation. Endpoint and bucket overrides use
  `CI_ARTIFACTS_S3_ENDPOINT` and `CI_ARTIFACTS_S3_BUCKET`.
- The helper uses the official AWS CLI 2.32.0, checksum-pinned in the runner's
  tool cache. No Python package install or custom S3 protocol is involved.

Artifacts live at `pants/<head>/<run>-<producer-attempt>/<native|release>.tar.gz`,
with a SHA256 object beside each. Consumers verify the digest before extraction.
The build publishes its producer attempt as a job output so a test-only rerun
still reads the successful build. Distinct runs and heads never overwrite it.

Rust caches live under `pants/cache/<OS-architecture>/<build|nightly>/<fingerprint>/`.
The fingerprint covers Cargo.lock, the Rust toolchain and the release linker script.
Restore selects the newest completed generation. Each generation includes only
the Rust target directory and Cargo's registry/git dependencies, excluding Cargo
credentials and installed programs. Cargo still checks source freshness. Release
and nightly linker modes never share a generation. Missing generations are cold;
authentication, network and corrupt-object failures fail the job.

The bucket's existing default retention expires this namespace after seven days.
No bucket policy, capacity or service rollout changes. After the reviewed change
merges and live upload/download/cache receipts pass, list and delete the old
repository Actions artifacts and caches, then read their storage totals again.
Reverting the workflow change restores the prior GitHub storage path.
