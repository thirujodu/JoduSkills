# JoduSkills Python V1.1 — Curriculum Progress Manifest

**Read this file first when resuming V1.1 curriculum work in a new session.** It is
the single source of truth for what has actually been authored, validated, and
applied versus what is still planned, so work is never silently repeated or
prematurely claimed complete. The full module/topic plan lives in
[`PYTHON_CURRICULUM_V1_1_BLUEPRINT.md`](./PYTHON_CURRICULUM_V1_1_BLUEPRINT.md).

Branch: `feature/v1.1-python-advanced-curriculum`. Nothing described here has been
committed, pushed, published, or deployed.

## Status definitions

- **Planned** — listed in the blueprint; no content authored yet.
- **Authored** — topic content written into `python_curriculum_v1_1.py`.
- **Code validated** — every example/exercise source executed via an isolated local
  subprocess and its output matched against the stored `expected_output`.
- **Content reviewed** — passed a dedicated editorial/content-quality pass (mirroring
  `CONTENT_QUALITY_REPORT.md`): checked for factual accuracy, non-duplication with
  existing/other new topics, and genuine (non-template) distinctness.
- **Ready for import** — passed `validate_expansion_modules` and
  `expand_python_curriculum --validate-only`/`--preview` with zero conflicts.
- **Imported as draft** — applied via `expand_python_curriculum --apply` against a
  real (not just test) database, still `is_published=False`.
- **Ready for publication** — editorially approved for the explicit, separate
  `validate_publication --publish` step (not yet performed for any V1.1 content).

## Module-level status (35 modules)

| # | Slug (when assigned) | Module | Topic target | Topics authored | Module status |
| ---: | --- | --- | ---: | ---: | --- |
| 1 | — | Python Introduction and Installation | 3 | 0 | Planned |
| 2 | — | Variables and Data Types | 4 | 0 | Planned |
| 3 | — | Operators | 5 | 0 | Planned |
| 4 | — | Conditional Statements | 5 | 0 | Planned |
| 5 | — | Loops | 5 | 0 | Planned |
| 6 | — | Strings | 6 | 0 | Planned |
| 7 | — | Lists | 5 | 0 | Planned |
| 8 | — | Tuples | 3 | 0 | Planned |
| 9 | — | Sets | 3 | 0 | Planned |
| 10 | — | Dictionaries | 5 | 0 | Planned |
| 11 | — | List, Set and Dictionary Comprehensions | 3 | 0 | Planned |
| 12 | `python-modules-and-packages` | Modules and Packages | 5 | 5 | **Complete** |
| 13 | `exception-handling` | Exception Handling | 5 | 5 | **Complete** |
| 14 | `file-handling` | File Handling | 5 | 5 | **Complete** |
| 15 | — | Object-Oriented Programming (OOP) | 8 | 0 | Planned |
| 16 | — | Regular Expressions (RegEx) | 4 | 0 | Planned |
| 17 | — | Iterators and Generators | 3 | 0 | Planned |
| 18 | — | Decorators | 3 | 0 | Planned |
| 19 | — | Lambda, Map, Filter and Reduce | 3 | 0 | Planned |
| 20 | — | Date and Time | 4 | 0 | Planned |
| 21 | — | Multithreading and Multiprocessing | 4 | 0 | Planned |
| 22 | — | Python with MySQL | 4 | 0 | Planned |
| 23 | — | JSON and REST API Integration | 4 | 0 | Planned |
| 24 | — | Testing and Debugging | 5 | 0 | Planned |
| 25 | — | Real-World Projects (+ 10 real-world projects) | 3 | 0 | Planned |
| 26 | — | List, Set and Dictionary Comprehensions (dup. check: see #11) | — | — | Merged into #11 above |
| 27 | `python-scope-and-namespaces` | Scope and Namespaces | 3 | 3 | **Complete** |
| 28 | — | Shallow Copy and Deep Copy | 3 | 0 | Planned |
| 29 | — | Virtual Environments and pip | 3 | 0 | Planned |
| 30 | — | Python Memory Management | 3 | 0 | Planned |
| 31 | — | Type Hinting and Annotations | 3 | 0 | Planned |
| 32 | — | Logging in Python | 3 | 0 | Planned |
| 33 | — | Working with CSV and Excel Files | 3 | 0 | Planned |
| 34 | — | Git and GitHub for Python Developers | 4 | 0 | Planned |
| 35 | — | Data Structures and Algorithms using Python | 12 | 0 | Planned |

**Totals: 150 topics planned, 18 authored (12.0%), 0 content-reviewed, 0 imported into
any real (non-test) database, 0 published. 4 of 35 modules fully complete
(#12, #13, #14, #27); 31 modules remain at 0 authored topics.**

Note on row #26: the blueprint's "List, Set and Dictionary Comprehensions" is listed
once, under its original requested number 26; it appears once in this table (row 11,
in learning order) to avoid a duplicate row. Module 25 ("Real-World Projects") and its
10 real-world project categories, and the 35 per-module mini projects described in the
blueprint, have not been authored yet (0 of 35 mini projects, 0 of 10 real-world
projects).

## Data file layout

Each authored module now lives in its own file under
`apps/courses/curriculum_modules/` (one `MODULE` dict per file), keeping files
manageable as more modules are authored:

- `exception_handling.py` — module #13, 5 topics
- `file_handling.py` — module #14, 5 topics
- `modules_and_packages.py` — module #12, 5 topics
- `scope_and_namespaces.py` — module #27, 3 topics

`apps/courses/python_curriculum_v1_1.py` is now a thin aggregator that imports each
`MODULE` and builds `NEW_MODULES`. Adding a new module means adding one new file
under `curriculum_modules/` and one import + list entry in that aggregator — no
other code changes are required.

## Authored topics ledger (detailed)

| Module | Topic slug | Title | Status | Verified by |
| --- | --- | --- | --- | --- |
| `exception-handling` (#13) | `handling-exceptions` | Handling Exceptions | Code validated | 103 backend tests incl. 19 expansion tests; subprocess-verified |
| `exception-handling` (#13) | `exception-hierarchy-and-multiple-except` | The Built-in Exception Hierarchy and Multiple Except Clauses | Code validated | same |
| `exception-handling` (#13) | `raising-chaining-and-custom-exceptions` | Raising, Chaining, and Custom Exception Classes in Depth | Code validated | same |
| `exception-handling` (#13) | `cleanup-with-try-finally-and-context-managers` | Cleaning Up Resources with try/finally and Context Managers | Code validated | same |
| `exception-handling` (#13) | `validating-input-data-with-exceptions` | Validating Input Data with Exceptions | Code validated | same |
| `file-handling` (#14) | `reading-and-writing-files` | Reading and Writing Files | Code validated | same |
| `file-handling` (#14) | `file-paths-with-pathlib` | Working with File Paths Using pathlib | Code validated | same |
| `file-handling` (#14) | `binary-files-and-buffered-io` | Binary Files and Buffered I/O | Code validated | same |
| `file-handling` (#14) | `file-modes-seeking-and-appending` | File Modes, Seeking, and Appending in Depth | Code validated | same |
| `file-handling` (#14) | `temporary-files-and-directories` | Working with Temporary Files and Directories | Code validated | same |
| `python-modules-and-packages` (#12) | `creating-and-importing-modules` | Creating and Importing Modules | Code validated | same |
| `python-modules-and-packages` (#12) | `standard-library-tour` | The Standard Library Tour | Code validated | same |
| `python-modules-and-packages` (#12) | `packages-and-init-py` | Packages and __init__.py | Code validated | same |
| `python-modules-and-packages` (#12) | `relative-vs-absolute-imports` | Relative vs. Absolute Imports | Code validated | same |
| `python-modules-and-packages` (#12) | `namespace-packages-and-module-design` | Namespace Packages and Module Design | Code validated | same |
| `python-scope-and-namespaces` (#27) | `local-global-nonlocal-scope` | Local, Global, and Nonlocal Scope | Code validated | same |
| `python-scope-and-namespaces` (#27) | `legb-rule-in-practice` | The LEGB Rule in Practice | Code validated | same |
| `python-scope-and-namespaces` (#27) | `closures-and-enclosing-scope-in-depth` | Closures and Enclosing Scope in Depth | Code validated | same |

All 18 authored topics' 54 code examples and 54 exercise solutions (108 total
snippets) were executed via isolated local subprocesses and their output verified
to match the stored `expected_output` exactly, batch-verified in one pass before
being written into the module files. None of the 18 authored topics have had a
dedicated editorial content-quality pass (the "Content reviewed" status) yet, and
**none have been imported into any real development or production database** — all
verification so far used Django's isolated test database only.

## Actual content counts so far (verified, not estimated)

- Modules with any authored content: 4 of 35 — and all 4 are now **fully complete**
  (no partially-authored module remains).
- Topics authored: 18 of 150 (12.0%).
- Content blocks: 18 × 13 = 234.
- Code examples: 18 × 3 = 54 (all subprocess-verified).
- Interview questions: 18 × 15 = 270 (of the 2,250 target).
- MCQs: 18 × 10 = 180, with 720 options (of the 1,500 MCQ / 6,000 option target).
- Practice exercises: 18 × 3 = 54 (all subprocess-verified).
- Mini projects authored: 0 of 35. Real-world projects authored: 0 of 10.
- Study materials authored: 0.

## Exact next task (resume point)

1. No module is partially authored anymore — modules #12, #13, #14, and #27 are all
   complete. The next batch should start a **new** module. Good next candidates,
   smallest first: Module 29 "Virtual Environments and pip" (3 topics, builds
   directly on #12), Module 19 "Working with CSV and Excel Files" (3 topics, builds
   on #14), Module 11 "List, Set and Dictionary Comprehensions" (3 topics), then the
   larger Module 15 "Object-Oriented Programming" (8 topics).
2. For each new topic: draft the 13-field content, batch-verify every example/
   exercise via isolated local subprocesses (one combined verification script per
   batch, not one call per snippet), run `validate_expansion_modules`, add the
   module to its own new file under `apps/courses/curriculum_modules/`, add one
   import + list entry to `python_curriculum_v1_1.py`, then run
   `expand_python_curriculum --validate-only`/`--preview` and the targeted
   `test_curriculum_expansion` suite; run the full backend suite at the batch's end.
3. Update this manifest's module table, data-file list, and ledger after each batch
   — do not mark a module "Content reviewed" or "Ready for import" without actually
   performing that step, and do not claim the 35-module course "complete" until
   every row above says so with real counts.
4. `expand_python_curriculum --apply` has so far only been exercised against
   Django's isolated test database (inside test cases). Applying it against a real
   local development database (a new, explicit step) has not been done in any
   session yet, and must not be done against production without separate owner
   approval.
