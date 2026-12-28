# Repo: `website-docs.lemonfiber.app`

**Status:** Accepted

The text of the documentation, for an operator or an integrator following
instructions. Markdown and MDX, Hippocratic 3.0. It builds nothing: the site in
`nightworksio/lemonfiber-euclid`, a project outside this organisation, reads
`src/content/docs/` from the default branch and renders it at
[lemonfiber.app/docs](https://lemonfiber.app/docs), beside the specification at
[lemonfiber.app/docs/spec](https://lemonfiber.app/docs/spec) and the contributor
pages at [lemonfiber.app/contribute](https://lemonfiber.app/contribute).

**Implements:** the org's user-facing documentation and the *build-in-the-open*
commitment of [governance](../50-governance/).

---

## Why this is a separate repo

The same floor that made the org multi-repo
([why each artefact has a repository of its own](README.md#why-each-artefact-has-a-repository-of-its-own)).
What an operator follows is written for a reader arriving from a search box, not
for a repository, so it belongs to none of the repositories it describes. It is not
folded into `spec` either: `spec` is where the specification is written and
checked.

## The one property to remember

**Text, not a site.** Every page a reader sees under `/docs` is either written here
or read by the site from the repository that holds what it describes. Nine pages are
of the second kind:

| Page | Read from |
|------|-----------|
| `api/ai-assistants` | `integration-mcp`, `README.md` |
| `api/home-assistant` | `integration-home-assistant`, `README.md` |
| `api/php-sdk`, `api/python-sdk`, `api/typescript-sdk` | each SDK's `docs/guide.md` |
| `commands/every-command`, `commands/reference` | `lemonfiber`, `reference/commands.md` and `reference/commands/`, at its newest release |
| `plugins/the-catalogue` | `lemonfiber-plugins`, `README.md` |
| `plugins/the-template` | `lemonfiber-plugins/template`, `docs/development.md` |

A wrong sentence on one of them is fixed in the repository it is read from
(`REPO-R45`).

## What's in it

```
website-docs.lemonfiber.app/
├── src/content/docs/   every page, one folder per section
├── scripts/            the generator of the lists on the pages, and its check
└── .github/            the shared checks and the workflow that tags a version
```

A page's address is its path without the extension, and a folder's `index.mdx` is
the folder's own page. A link between pages is relative (`REPO-R110`), because an
address written from a site's root names one site's layout and breaks under the
next.

## Versions

The documentation of every released minor version from 0.16 on is kept under the
tag `docs-v<major>.<minor>` (`REPO-R111`). A nightly workflow cuts each one at the
head of `main` once its release's day is over in UTC, and nothing moves or deletes
it. Which of them the site shows, and under what
address, is set in the site.

## Maintenance

The pages, and the lists on them that come from lemonfiber's published files: the error codes, the services, the payload kinds. A generator writes those into the pages as plain Markdown from lemonfiber's newest release (`REPO-R123`), because the site shows no component of this repository. A pull request opened here by the release App moves them to each new release. CI is the shared `gates` workflow — markdownlint,
typos, the link check over what leaves the documentation, actionlint, the citation
gate — with `codeql`, `sonar` and `scorecard` as every repository runs them
(`Q-R56`). Its issues are among the tasks the contributor pages list.

## Requirements

| ID | Requirement |
|----|-------------|
| **REPO-R45** | Every documentation page MUST be rendered from the repository that owns its source; this repository MUST NOT hold a second copy of it, except as `REPO-R123` says. |
| **REPO-R46** | *Withdrawn: no page here is a pinned copy of another repository's file; the site reads each from the repository that owns it. The number is not reused.* |
| **REPO-R47** | *Withdrawn: nothing here builds. The number is not reused.* |
| **REPO-R48** | *Withdrawn: no mirrored content is held here. The number is not reused.* |
| **REPO-R49** | *Withdrawn: no page here is a pinned copy of another repository's file. The number is not reused.* |
| **REPO-R50** | *Withdrawn: this repository holds no templates. The number is not reused.* |
| **REPO-R51** | *Withdrawn: this repository publishes nothing. The number is not reused.* |
| **REPO-R52** | *Superseded: the specification is rendered at lemonfiber.app/docs/spec. The number is not reused.* |
| **REPO-R53** | *Withdrawn: this repository publishes no address, so it redirects none. The number is not reused.* |
| **REPO-R68** | *Withdrawn: this repository publishes nothing. The number is not reused.* |
| **REPO-R80** | *Withdrawn: this repository publishes no route. The number is not reused.* |
| **REPO-R81** | *Withdrawn: the navigation is the site's, built from the folders. The number is not reused.* |
| **REPO-R82** | *Withdrawn: carried by REPO-R45, since no page here is mirrored. The number is not reused.* |
| **REPO-R83** | *Withdrawn: this repository publishes nothing. The number is not reused.* |
| **REPO-R88** | *Withdrawn: no pins are held here. The number is not reused.* |
| **REPO-R89** | *Withdrawn: carried by REPO-R111, since nothing is built here. The number is not reused.* |
| **REPO-R90** | *Withdrawn: the version switcher is the site's. The number is not reused.* |
| **REPO-R109** | This repository MUST hold the documentation's own pages under `src/content/docs/`, and MUST NOT hold anything that builds, deploys or serves a site. |
| **REPO-R110** | A page MUST link another page of the documentation by a relative address: the other page's file where it is held here, or its address where it is read from another repository. |
| **REPO-R111** | The documentation of every released minor version from 0.16 on MUST be kept under the tag `docs-v<major>.<minor>`, cut from `main` once the day the version was released is over in UTC, and such a tag MUST NOT be moved or deleted. |
| **REPO-R123** | A list a page here takes from lemonfiber's published files MUST be written into the page as plain Markdown by a generator in this repository, from lemonfiber's newest release at the commit one file here names, and never by hand. A check on every pull request MUST refuse a page using a component the site's reader does not show, a list differing from what the generator writes, an empty list, and a family of error codes without a page. |

## Related

- [Why each artefact has a repository of its own](README.md#why-each-artefact-has-a-repository-of-its-own)
- [The board snapshot](../70-operations/board-format.md) — what the roadmap at lemonfiber.app renders
