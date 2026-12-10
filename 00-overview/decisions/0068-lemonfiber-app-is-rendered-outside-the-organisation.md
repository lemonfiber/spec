# ADR-0068: `lemonfiber.app` is rendered outside the organisation, from its repositories

**Status:** Accepted
**Date:** 2026-12-10
**Decided:** 2026-12-10, by the maintainer, Wessel Verheij: `lemonfiber.app` is rendered by the
site in `nightworksio/lemonfiber-euclid` from this organisation's repositories, and no repository
here builds, deploys or serves a site; `website-docs.lemonfiber.app` holds the documentation's
pages and `spec` publishes no rendering of itself.

**Supersedes** [ADR-0015](0015-docs-site-renders-what-it-does-not-own.md) and
[ADR-0040](0040-three-sites-each-with-one-reader.md).

## Context

ADR-0015 built a documentation site in this organisation that rendered text it did not
own, from pinned mirrors of the repositories that own it. ADR-0040 split that into three
sites, each built and deployed from a repository here: `website-lemonfiber.app`,
`website-docs.lemonfiber.app` and `website-contribute.lemonfiber.app`, with a shared
component kit in `website-kit`.

`lemonfiber.app` is now rendered by a site in `nightworksio/lemonfiber-euclid`, outside
this organisation. It reads the text from the repositories here, where the text is
written and reviewed:

| Address | Read from |
|---|---|
| `lemonfiber.app/docs` | `website-docs.lemonfiber.app`, `src/content/docs`, and the pages each owning repository holds: the SDK guides, the Home Assistant and AI-assistant guides, the command reference, the plugin catalogue and the plugin template |
| `lemonfiber.app/docs/spec` | `spec` |
| `lemonfiber.app/docs/contribute` and `lemonfiber.app/contribute` | `lemonfiber`'s architecture notes, `brand`'s guides, the community files in `.github`, and the READMEs of the repositories a contributor works in |
| `lemonfiber.app/roadmap` | the board snapshot `spec` publishes |

The sites this organisation built rendered the same text a second time, from other
revisions, under other addresses. `website-lemonfiber.app`,
`website-contribute.lemonfiber.app` and `website-kit` are deleted,
`website-docs.lemonfiber.app` publishes no site, and `docs.lemonfiber.app`,
`contribute.lemonfiber.app` and `www.lemonfiber.app` no longer resolve.

## Decision

**No repository in this organisation builds, deploys or serves a site.** The
repositories hold the text; `lemonfiber.app` renders it.

- `website-docs.lemonfiber.app` holds the documentation's own pages under
  `src/content/docs` and nothing that builds a site
  ([REPO-R109](../../30-repos/website-docs.md)). A link between its pages is relative
  ([REPO-R110](../../30-repos/website-docs.md)), and the documentation of each released
  minor version is kept under a `docs-v<major>.<minor>` tag
  ([REPO-R111](../../30-repos/website-docs.md)).
- `spec` publishes no rendering of itself. It is authored, checked and edited here, and
  its pages are read at `lemonfiber.app/docs/spec`.
- A page another repository owns is written and fixed in that repository, as ADR-0015
  had it. Only the rendering moves.

## Alternatives considered

| Option | Why it lost |
|---|---|
| Keep the three sites beside the one outside | Two renderings of one page from two revisions, under two addresses: the disagreement ADR-0040 set out to end, between sites rather than within one. |
| Move the documentation's pages into the repository that renders them | The pages would leave the organisation, its review and its prose gates, while the code they describe stays here. |

## Consequences

### Positive

- One rendering of each page, at one address.
- The organisation's CI checks the text; building and serving the rendering is the
  renderer's.

### Negative

- What the renderer does with a page is not checked here. A component a page imports
  renders nothing at `lemonfiber.app/docs`, and a broken route shows only there.
- Which revision of a repository a page is read at is set where the site is rendered,
  not by a pull request here.

### Neutral

- The documentation's version tags, `docs-v0.16` on, stay in
  `website-docs.lemonfiber.app` for the renderer to read.

## Revisit if

- The rendering moves back into this organisation, or to another site.
- A page needs something the renderer cannot show, such as a table generated from a
  contract.

## Related

- [ADR-0015](0015-docs-site-renders-what-it-does-not-own.md) and
  [ADR-0040](0040-three-sites-each-with-one-reader.md), the decisions this supersedes
- [website-docs.lemonfiber.app](../../30-repos/website-docs.md)
- [The board snapshot](../../70-operations/board-format.md)
