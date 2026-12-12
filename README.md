# Queue item 582 / TODO-11185: company check planning

Source proposal: `perf/node-package-ancestor-resolution`, head `5a120e1edad38a0b58107c3fe10d75dcd6257d62`,
against DSpotDevelopers/pants `dspot/2.33.2-patched` at
`e2149ac816edb5f6bc57d4d40a808d24c2a9bd38`.

The three raw Actions job responses retain every job and step, including post-action
steps and skipped jobs. The slowest step is the native scope/heavy/engine planner:
250 s (run 49026883449), 227 s (49026340763), 233 s (49025666340).
The first-job-start to last-job-completion intervals are 741, 730 and 610 s.

The Python CPU profile samples the worker's own fresh Pants daemon, not a production
process. Owning-package lookup occupies 6.00 of 63.96 sampled thread seconds. The
45-second sampler reported a 1.38-second lag, so percentages are approximate and
summed thread samples are not wall time. The workunit trace puts transitive target
resolution at 91.63 of 97.62 goal seconds; native Python parser spans cover 3.83 s of
interval union. This identifies repeated ancestor target expansion and field scans,
not parser execution, as work to remove. The source change reuses the already shared
package target collection with the same AncestorGlobSpec predicate and ordering.

## Native correctness control

Both parameterized native tests first assert exact nearest owners, third-party
links, sibling boundaries and independence from a query tag. At `bd1e103` they then
fail on four repeated address-expansion workunits; at `5a120e1` they pass with zero.
No test-selection rule, runner size, capacity, shard or timeout changes.

## Focused qualification

The published +dspot.27 launcher runs the checkout's source tests and its published
native resources, using the packaged 3.14 interpreter on PATH, two rule threads and
one local process slot. The two optional self-hosting plugins are absent from this
packaged launcher environment. No selected suite is skipped.

```bash
PATH=/jobs/codex-q-r1-20261101/cache-disk/xdg-cache/nce/02aababd3a131c6faa6ca6317a66be1400421e3717ab97a3215fb08ab9404b68/bindings/venvs/2.33.2+dspot.27/bin:$PATH \
PANTS_VERSION=2.33.2+dspot.27 \
PANTS_BOOTSTRAP_URLS=/home/adrian/worktrees/company-codex-q/pants-bootstrap-urls.json \
PANTS_RULE_THREADS_CORE=2 PANTS_PROCESS_EXECUTION_LOCAL_PARALLELISM=1 \
/usr/local/bin/pants --no-pantsd --no-watch-filesystem \
  '--backend-packages=-["pants_explorer.server", "internal_plugins.test_lockfile_fixtures"]' \
  fmt lint check test \
  src/python/pants/backend/javascript/package_json.py \
  src/python/pants/backend/javascript/package_json_test.py \
  src/python/pants/backend/javascript/dependency_inference/rules.py \
  src/python/pants/backend/javascript/dependency_inference/rules_test.py \
  src/python/pants/backend/javascript/goals/test.py \
  src/python/pants/backend/javascript/goals/test_test.py \
  src/python/pants/backend/javascript/nodejs_project_environment.py \
  src/python/pants/backend/javascript/nodejs_project_environment_test.py \
  src/python/pants/backend/javascript/resolve.py \
  src/python/pants/backend/javascript/resolve_test.py \
  src/python/pants/backend/javascript/nodejs_project_test.py
```

All six test targets pass; formatting, lint, visibility and strict MyPy pass.
For the red/green cells use the same setup, goal `test`, only `package_json_test.py`,
and `--pytest-args='-k owning_package'`.

The final qualification also checks all four production caller modules. Before their
ordinary implicit bindings are added, MyPy reports six missing-input errors; the
final eleven-file check passes. The measured ownership module itself is unchanged
at the final head. The existing source and runtime test behavior stays the same.

## Matched planner measurement

The frozen company input is `0853262ddfa3b881a51decb613bbd79c4eefbb66` (the
financial-report-chain merge), with its first parent as the native selection base.
`commands/planner-step.sh` is that checkout's actual native_scope step, with only
its PID-directory cleanup trap removed: the measurement uses its own PID folders,
not the checkout's default daemon folder. The query commands and planner outputs
are unchanged. `commands/run-planner.py` runs the step and records wall time, the
exact backend module hash and daemon RSS high-water mark.

The runtime is an isolated, relocatable copy of the published +dspot.27 environment;
the copied console entry point's shebang names that copied interpreter. The supported
development `NO_SCIE_WARNING=1` entry is used consistently for both variants.
The ordinary runner's launcher, package cache and installed runtime are untouched.
Both variants have fresh isolated daemons, two rule threads, one local process slot,
the same on-disk caches and identical frozen company inputs. Between runs the own
baseline daemon is stopped and only `pants/backend/javascript/package_json.py` in
the copied runtime is replaced with the source proposal's file. There is no Python
path injection, by-file loader, custom backend or changed selection.

```bash
cd /home/adrian/worktrees/company-codex-q
python3 /jobs/codex-q-r1-20261101/outbox/582-ci-speed/run-planner.py native-before-isolated
# stop only that measurement's own daemon; copy the proposed package_json.py
python3 /jobs/codex-q-r1-20261101/outbox/582-ci-speed/run-planner.py native-after-isolated
```

The directories retain the full step output, timings and every plan-* receipt.
The original published module is SHA256
df1894b0c94c7176f4a6b817d990d1e6217d67357848415650aa0c978154dd39.
The measured baseline includes 3.8 seconds building the helper's two PEX files;
this cache warmup is not attributed to the source change.

Baseline: 306.767658 s, exit 0. Candidate: 282.671832 s, exit 0.
Observed reduction: 24.095826 s (7.8547%). Excluding the baseline's 3.8-second
helper PEX warmup leaves an observed reduction of about 20.3 seconds.
All seven outputs/receipts are byte-identical, including the 23 selected addresses.
See output-comparison.json for hashes and complete per-file counts.
Daemon RSS high-water marks: 3,197,768 KiB and 3,188,140 KiB. No meaningful memory
saving is claimed. The successful pair adds no cgroup OOM kills.
This is one local pair, not a statistical or hosted performance guarantee.

These are local observations, not a released-build or hosted speed claim. The first
attempt overlapped other qualification work and did not finish under the line's
5-GiB memory cgroup; it is excluded. The paired measurements run after the other
processes finish. Hosted after, release/adoption, merge and a lower next typical
company PR step remain required for the queue item's done condition. No live
service, production checkout or company data was changed.
