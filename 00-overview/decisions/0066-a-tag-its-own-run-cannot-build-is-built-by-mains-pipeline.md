# ADR-0066: A tag its own run cannot build is built by `main`'s pipeline

**Status:** Accepted
**Date:** 2026-11-30
**Decided:** 2026-11-30, by the maintainer, Wessel Verheij: a version tag whose own run
cannot build it is built by a maintainer's dispatch of `release.yml` from `main` naming the
tag. The run builds the tagged commit's tree unchanged, takes from `main` only the workflow
and the runner of each target, refuses where the targets, the artifacts or the `cargo-dist`
version differ, signs a second attestation per artifact naming the tag, the tagged commit,
`main`'s commit and the run, may build any version tag with no published release and replace
an unpublished draft of it, and leaves a draft a person publishes. The machinery is patched
into the generated `release.yml`, one pipeline for both triggers.

## Context

A tag push runs the workflow file and the configuration of the tagged commit. The runner
each target builds on is `cargo-dist` configuration in the workspace's `Cargo.toml`, so a
tag whose commit names a runner GitHub no longer offers has a run that cannot start that
target's build, and nothing at that commit can change it. The tag cannot be cut again
either: no tag is ever moved ([the train's two steps](../../70-operations/releasing.md#the-trains-two-steps)),
and the core's tag ruleset forbids deleting a `v*` tag to everyone.

A `workflow_dispatch` run uses the workflow file of the branch it is dispatched from and
checks that branch's tip out unless told otherwise. `cargo-dist`'s own `dispatch-releases`
builds the dispatched branch's tip and names it with the tag; it does not build another
commit's source. GitHub's build-provenance attestation names the run, so a run dispatched
from `main` is attested as `main`, `main`'s commit and `workflow_dispatch`, whatever it
checked out.

## Decision

`release.yml` takes a `workflow_dispatch` with one input, the tag (`OPS-R97`):

- The plan job refuses unless the run was dispatched from `main` by an account holding the
  admin or maintain role, the name is exactly a release or pre-release tag, read before any
  shell or checkout uses it, the tag names a commit `main` holds, that commit's workspace
  declares the tag's version, and no published release exists for it.
- Every job checks out the tagged commit and refuses any other. The plan is the tagged
  commit's own, with each target's runner replaced by the one `main`'s plan names for the
  same target; the run refuses where the two plans name different targets or artifacts, or
  differ in anything else a build entry carries, or where the tagged commit's `cargo-dist`
  version is not `main`'s.
- Each artifact carries a second attestation the run signs, of predicate type
  `https://lemonfiber.app/attestations/release-source/v1`, naming the tag, the tagged
  commit, `main`'s commit and the run. Before the release is written the run verifies every
  checksum and both attestations of every artifact.
- The run deletes a draft of the tag nobody published and writes the draft against the
  tagged commit. A published release refuses the run. No step creates, moves or deletes a
  tag.
- The workflows that put the changelog, the contract and the NAS templates on a draft take a
  dispatched run of `main` as they take a tag's, reading the tag and its commit from what the
  run recorded and holding the tag to that commit again through the API.

## Alternatives considered

| Option | Why it lost |
|---|---|
| Delete the tag and cut it again from `main` | A tag never moves, and the ruleset that says so has no bypass; an exception for one tag is an exception for every tag after it. |
| Release the next patch from `main` instead | The core's tag gate refuses a version with no manifest, and a patch has none; the unbuilt tag would stay as a version nobody can install. |
| `cargo-dist`'s `dispatch-releases` | It builds the dispatched branch's tip, so what ships would be `main`'s source under the tag's name. |
| A hand-written `release-rebuild.yml` | Two copies of the build jobs, one of them run only when something has already gone wrong, and kept in step with the generated one by hand. |
| `main`'s whole `cargo-dist` table over the tagged tree | The tagged commit's `Cargo.toml` would not be what is built, so what ships would not be exactly what the tag declares. |
| The release body as the only statement of the source | An unsigned sentence anybody with write access to the release can edit. |
| Only a tag whose own run failed | A tag whose run drafted a release that must be built again would have no way to be. |

## Consequences

### Positive

- A tag stays where it was cut, and what ships is exactly its tree.
- The source of such a release is a signed statement a consumer can check, not a claim.

### Negative

- Its build provenance names `main`, not the tag, so verifying it takes `--source-ref
  refs/heads/main` and the second attestation for the source.
- A compromise of `main`'s `release.yml` reaches every version tag with no published
  release, not only the next one.

### Neutral

- A tag whose own run builds is released as before; the dispatch is never needed for it.

## Revisit if

- GitHub's attestation can name a checkout other than the run's own commit.
- `cargo-dist` can build a given tag's tree from a workflow at another ref.

## Related

- [OPS-R1, OPS-R97](../../70-operations/releasing.md)
