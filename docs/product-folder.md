# The product folder: `forge/` in a product's repository

> Designed 2026-12-05, at the owner's word. What is built is marked *(built)*; everything else is *(designed)* and
> nothing reads it yet. The first product with the folder is cancho-os.

## 1. Why

Forge works on a product's repository. What Forge must know of a product, it has been told by a session each time: the
flow of stages, each stage's role, the facts a stage is handed (a camera's descriptors), the checkout the stages read,
the gate, and which other repositories the work may reach. Those are the product's, and they change with its code. So
they are kept with its code, in a folder `forge/` at the top of its repository, and Forge reads them from a checkout.

`docs/autonomy.md` section 3 designed one registry of every repository (`needs`, `pins`, `gate`) kept in the company.
The folder is the other half and does not replace it: a product says of itself what it needs and whom its work may
reach; the company's registry says which repositories Forge may touch at all and under which merge policy. Where both
speak, the registry is the bound: a sibling the registry does not hold cannot be reached, whatever a product's folder
says. *(The registry is not built. Until it is, the folder's word is checked by `forge product issue` alone.)*

## 2. What is in it

```
forge/
  README.md                 what this folder is, for a person who finds it
  product.md                what the product is for, whom it serves, what it will not do, and where it is going next
  siblings.tsv              the other repositories its work may reach, and whether an issue may be opened in each (section 3)
  features.tsv              the features: name, state, where its folder or its record is
  features/<name>/          one feature a folder
    flow.tsv                the stages and their needs (docs/feature-pipeline.md section 26)
    roles/<stage>.md        what each stage is told (and roles/<stage>.files for a one-question stage)
    in/brief.md             what is asked, in the owner's words
    in/                     and the facts the stages are handed: measured, with where each came from
```

Rules of the folder:

1. **Strategy and decisions, not a second design.** `product.md` says what and why and points at the product's own
   documents for how. A design that is in the product's `docs/` is named there by its path and not copied.
2. **Facts say where they came from**: measured on which device and when, or copied from which document, or the
   session's memory (marked so, as `in/uvc-tables.md` does).
3. **Nothing private**: no serial number, no whole address of a real board, no picture a camera took, no key. The
   folder is as public as the repository.
4. **A run is not kept in it.** A feature's run directory (`out/`, `asks/`, the journal) is made beside the checkout
   by whoever starts the stages; what a finished feature leaves in the repository is its code, its documents and a line
   in `features.tsv`.
5. **The folder is protected** in the sense of `docs/autonomy.md` section 4 *(designed)*: a change to `forge/` is a
   change to what Forge may do for the product, and is not mergeable by policy.

`features.tsv`, a line a feature, three parts apart by a tab: `<name>`, `<state>` (`asked`, `designed`, `cut`,
`built`, `dropped`), and a path in the repository (its folder while it is open, its document once it is built).
*(designed; no program reads it)*

## 3. Siblings, and issues in them

A product's work finds faults that are not its own: the compiler refuses what it should take, a tool lacks a flag (the
tools' `write` made no directory, found by the camera case and filed by hand as cancho-tools issue 79). Today a session
decides where an issue goes and asks the owner each time. The folder makes that a file:

```
<name>	<owner>/<repository>	<relation>	<issues>
```

a line a sibling, the four parts apart by one tab (`src/product_siblings.cho` has the exact rules).

* `relation` is `needs` (the product is built with it, pins it or carries its files), `feeds` (it is built with the
  product) or `beside` (they are used together). It is the product's half of the registry's `needs`.
* `issues` is what Forge may do there for this product's work: `none`, `draft` or `open`.
  * `none`: nothing. The fault is written in the product's own record and stays there.
  * `draft`: the issue is written as a file and waits for the owner's word; whoever has the word opens it.
  * `open`: it may be opened with no word.

**`forge product issue <product-dir> <sibling>`** *(built)* reads `forge/siblings.tsv` and answers `draft <repo>` or
`open <repo>`, or refuses: `siblings-missing`, `siblings-invalid`, `sibling-unknown` (the repository is on no line: the
product has no business there), `sibling-issues-closed`. It opens nothing and writes nothing: Forge holds no token that
could. It is the question a stage's agent command asks before it leaves an issue, and the one a publishing step will
ask before it opens one.

**Not built**, and the order to build it in:

1. A stage's word for "this is another repository's fault" (section 43 of the feature pipeline found the lack: a stage
   has no word for "this is the operator's fault" either). An order line `issue <sibling> <path>` for each sibling
   whose word is `draft` or `open`, and a journal line when a stage leaves one. A stage then cannot name a repository
   the folder does not.
2. A bound on issues a feature, as on returns.
3. Opening one whose sibling says `open`, by the step that publishes (`docs/pr-publish.md`), with the same evidence
   rule as a pull request. Until then every word is in effect `draft`.

## 4. How Forge reads it

*(built, a measurement's tool)* `spike/feature/start.sh <product checkout> <feature> <run dir>` makes a run directory
from `forge/features/<feature>/`: it is `spike/feature/webcam/start.sh` with the product's folder in place of Forge's
own copy.

*(designed)* `forge feature start <product-dir> <feature> <run-dir>` in Forge itself, refusing a feature that is not in
`features.tsv`; and `forge company` reading a product's gate and pins from the folder in place of the manifest.

## 5. What is not measured

No stage has yet been run from a product's folder, and no issue has been drafted through `forge product issue`.
Checked by hand on cancho-os's folder (its pull request "forge/: what Forge is told of this product"): the command
answers `draft <repo>` for each of its six siblings and `sibling-unknown` for a repository it does not name;
`start.sh` makes a run directory from it whose roles are byte for byte Forge's own copy, and `forge feature next`
reads it. In the gate: 6 unit tests (`tests/product_siblings_test.cho`) and 11 checks (`scripts/check_product.sh`). The
camera case's files in cancho-os are the ones the runs of sections 38 to 45 of the feature pipeline used, moved.
