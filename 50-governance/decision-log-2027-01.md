# Decision log: January 2027

**Status:** Accepted

Every decision the maintainer made in January 2027, in the order it was made, and where it
now lives in this specification. How a decision is recorded is in the
[decision log](decision-log.md).

"The user" is the project's maintainer. "Main" is the coordination of the work on the
maintainer's behalf, within what the maintainer has decided.

---

## 2027-01-01

| Decision | Where it lives |
|----------|----------------|
| General code moves to Lunarlight as soon as Lunarlight holds what a part needs, in whichever version is being built; `0.25.0` is the version by which every part has moved. Decided by the user, 2027-01-01 | [ADR-0070](../00-overview/decisions/0070-code-that-is-not-about-a-media-stack-comes-from-lunarlight.md), [Lunarlight](../20-architecture/lunarlight.md) |
| PromQL is read and answered by Lunarlight's `promql` over the core's store, in place of the copy of `promql-parser` the core carried and the core's own evaluator, which the decisions of 2026-12-17 chose. Decided by the user, 2027-01-01 | [The query language](../20-architecture/contracts/capability-contracts-metrics.md#the-query-language), `ARCH-R548` |
| A push endpoint already kept whose address carries a login, or is longer than 2048 bytes, is no longer woken, and its failure says that the phone registers again. Decided by Main, 2027-01-01 | [What may change for an operator](../20-architecture/lunarlight.md#what-may-change-for-an-operator) |
| The error model stays lemonfiber's own, since the web API's contract is made from its types. Decided by Main, 2027-01-01 | [What stays](../20-architecture/lunarlight.md#what-stays) |

## Related

- [Decision log](decision-log.md)
- [Change lifecycle](change-lifecycle.md)
- [Architecture decision records](../00-overview/decisions/README.md)
