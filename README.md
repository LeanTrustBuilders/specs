# specs

The specifications shared by the [LeanTrustBuilders](https://github.com/LeanTrustBuilders) tools.
Every tool reads or writes these, so any tool can be replaced by another that follows them.

| spec | version | what it defines |
|---|---|---|
| [S1: declaration key](S1-declaration-key.md) | 3 | how a declaration is identified *as it was at some point*: name at a commit and toolchain, and four hashes (meaning, local, defaults, content); the meaning, local and defaults hashes follow the rule that draws the `meaning` graph (`ltb-meaning/2`), and the content hash is the same walk with proofs kept (`ltb-content/1`) |
| [S2: dataset](S2-dataset.md) | `ltb-dataset/2` | what a tool knows about a compiled project, as files: nodes, edges by notion of dependency, and facets |
| [S3: evidence records](S3-evidence.md) | `ltb-evidence/2` | judgements and facts about declarations, never anonymous: reviews, problem reports and questions, the discussion and statuses about them, tests, named results; the rubrics that reviews and problems name axes of (`ltb-rubric/1` suggested); and the evidence stores that hold them (`ltb-evidence-store/1`, with a name each) |

The design they come from is in
[LeanTrustBuilders/design](https://github.com/LeanTrustBuilders/design/tree/main/AI_initial_docs),
in particular `suite-design.md` (the suite), `reviews.md` (the review fields),
`dependency-testing.md` (the notions of dependency), and `status.md` (what has been built).

## Implementations

| role | implementation |
|---|---|
| writes S2, following S1 | [extractor](https://github.com/LeanTrustBuilders/extractor) (`trust-extract`) |
| reads S2 and S3; computes statuses, threads and coverage; reads and checks evidence stores | [evidence-core](https://github.com/LeanTrustBuilders/evidence-core) |
| fills an evidence store from GitHub issues and comments, and checks changes to it | [evidence-store](https://github.com/LeanTrustBuilders/evidence-store) |
| shows S2 and S3: a library's site, one claim's page with its reviews | [referee-site](https://github.com/LeanTrustBuilders/referee-site) |
| records annotations exported as S2 facets | [annotations](https://github.com/LeanTrustBuilders/annotations) (`TrustAnnotations`) |

## Schemas

JSON Schemas (draft 2020-12) for `meta.json`, the lines of `decls.jsonl`, and evidence records, in
[`schemas/`](schemas/). They allow fields they do not list: readers ignore those.

## Conformance vectors

[`vectors/`](vectors/) holds:

* `fixture-a/` and `fixture-b/`: two datasets written by the extractor (0.21.0) from a small project
  in two versions. Version B changes a definition (`double`), rewrites a statement (`triple_one`), changes
  only a proof (`triple_two`), renames a binder (`triple_comm`), renames a theorem
  (`triple_three` to `triple_three'`), changes the tactic that fills a data argument (`bump`), and
  changes a default proof (`Bounded`);
* `fixture-b-partial/`: version B extracted as if the module `Fixture.Uses` did not build: it and
  the root module, which imports it, are listed in `library.unavailable`;
* `fixture-b-closure/`: version B extracted with `--upstream-closure term`: the upstream
  declarations the closure reaches are nodes, with edges of their own (`upstream-<notion>`);
* `fixture-bridges/`: a module of version B that rebuilds version A's `double` with `bridge_import`,
  states that the old version equals the new one, and proves it with `@[bridge]`;
* `fixture-restored/`: version B with that module, extracted with `--restored`: the facet
  `bridge.restored` gives what rests on `double` its hash with `double` keeping its old one;
* `fixture-a2/`: version A with a class `Doubler` whose law is a field, and
  `fixture-restored-structure/` a version C where `Doubler` repackages it in a class, with a module
  that rebuilds A's `Doubler` and proves the two correspond (`up-to`), extracted with `--restored`;
* `fixture-a3/`: that version A with definitions characterized by a property, and
  `fixture-characterized/` a version C where each is rewritten, extracted with `--restored` and
  `--characterized` fixture-a3: those whose characterization kept its property (`big`; `far`, whose
  property mentions `big`; `fourfold`, whose property mentions the bridged `Doubler`) keep their old
  hashes. `loop` changed, and its characterization, though proved, rests on it; `capped` is characterized
  on a domain only; `other` by another property;
* `records.jsonl`: reviews made against version A (one, of `dblTwice`, against `fixture-a2`, and three
  against `fixture-a3`), a problem report, a status closing it, and seven carries: two citing `double`'s
  goal and bridge, one restored (`double_triple`, `eq`), one restored through `Doubler`'s bridge
  (`dblTwice`, `up-to`), and three to `fixture-characterized` (`useFar` by two characterizations,
  `useFourfold` by one and a bridge, `useLoop`) (`ltb-evidence/2`, rubric `ltb-rubric/1`);
* `expected-status.json`: the status each record must have against version B, with the rewritten
  dependencies named when version A is available, and `expected-status-partial.json` against
  `fixture-b-partial` (the record about a declaration of `Fixture.Uses` is `unavailable`);
* `expected-carries.json`: whether each carry is valid: against `fixture-bridges`, the carry of the
  review of `double` is, the carry of a review of `triple` by `double`'s bridge is not; against
  `fixture-restored`, the restored carry of the review of `double_triple` is, and against
  `fixture-restored-structure` that of the review of `dblTwice`; against `fixture-characterized`, those of
  `useFar` and `useFourfold` are, that of `useLoop` is not.

The vectors are generated by the implementations, not written by hand (`records.jsonl` was re-keyed
through each new `fixture-a`, which gives its records new ids), and CI checks them against the
schemas and S2's order of facet lines, and that evidence-core reproduces the expected statuses. The extractor's own test pins how each hash moves
between the two versions.

## Changing a spec

Adding is not a new version: a facet or an edge notion (register the facet in S2 by pull request), a
field, an allowed value, an axis of a rubric. Readers ignore what they do not know. Changing what an existing field means is a new version, with new vectors. An attribute's
annotation payload is versioned by TrustAnnotations, on the same terms (S2).

We are in the prototype phase: a new version replaces the previous one, and the tools and stores move
to it together; nothing keeps reading the old one.
