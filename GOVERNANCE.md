# Governance

## Who decides

Open ECG Check is maintained by Omara Christian Kenneth. The maintainer reviews and merges changes, makes releases and
enforces the code of conduct. More maintainers may be added from the Kardiasense team or from regular contributors; any
addition is announced in a public issue.

## Ownership

The copyright is held by Omara Christian Kenneth (see [NOTICE](NOTICE)). If it is later assigned to Kardiasense as a
company, NOTICE and this file will be updated and the change announced in a public issue. The licence does not change:
every released version stays available under Apache 2.0.

## How decisions are made

Changes are proposed in issues and pull requests, in public. Larger changes are discussed in an issue first. The
maintainer aims for agreement with contributors and decides when there is none, giving reasons in the issue.

## Principles that do not change

- The tool stays offline and keeps NumPy as its only runtime dependency.
- Reports hold totals only, never patient data.
- A check says "too few to judge" rather than give a number it cannot support.
- The tool stays under the Apache 2.0 licence.

## Releases

Releases follow semantic versioning and are tagged on GitHub. Each one is listed in [CHANGELOG.md](CHANGELOG.md).

## If the maintainer steps away

If the project is no longer maintained, the maintainer will say so in the README and archive the repository, or hand it
to a new maintainer agreed in a public issue.
