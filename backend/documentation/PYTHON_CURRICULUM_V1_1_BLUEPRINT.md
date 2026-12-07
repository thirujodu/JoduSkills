# JoduSkills Python Programming â€” V1.1 Beginner-to-Advanced Curriculum Blueprint

**Status: planning + infrastructure complete; content authoring is in progress across sessions.**
This document replaces the earlier 11-module/25-topic draft with the complete, required
35-module curriculum. See
[`PYTHON_CURRICULUM_V1_1_PROGRESS_MANIFEST.md`](./PYTHON_CURRICULUM_V1_1_PROGRESS_MANIFEST.md)
for the authoritative, resumable, per-module/topic status â€” read that file first when
resuming this work in a new session.

## Purpose and scope

This blueprint plans the expansion of the existing, published `python-programming`
course from its current Beginner-only scope (3 modules, 9 topics) into a complete
35-module Beginner-to-Advanced Python curriculum, without disturbing anything already
live. It is a planning document; it does not itself add content. The companion
infrastructure that safely applies this plan, module by module, is
[`apps/courses/curriculum_expansion.py`](../apps/courses/curriculum_expansion.py),
run through the `expand_python_curriculum` management command, with authored data in
[`apps/courses/python_curriculum_v1_1.py`](../apps/courses/python_curriculum_v1_1.py).

### Non-negotiable constraints (carried over from `AGENTS.md` and `PROJECT_CONTEXT.md`)

- The existing published Beginner modules/topics (`python-basics`, `python-control-flow`,
  `python-reusable-code`, 9 topics, 99 content blocks, 27 examples, 135 interview
  questions, 27 exercises, 9 assessments, 90 MCQs) are **never modified** by this
  work. They keep their IDs, content, and published state. See "Mapping existing
  content into the final syllabus" below for how they relate to the 35 new modules.
- Every new module/topic/resource is created **unpublished** (`is_published=False`).
  Publication remains a separate, explicit, reviewed action per topic/module via
  `validate_publication`. Nothing in this plan is visible to a student until that
  separate step is run.
- No student progress, enrollment, bookmark, or assessment attempt is ever touched.
  Completed course status and internship eligibility are never revoked by adding
  unpublished draft content; the expansion engine refuses to touch any already-
  published row (see "Safety properties" in `curriculum_expansion.py`).
- `Category -> Course -> Module -> Topic -> Assessment` remains the hierarchy. No new
  course, category, or alternate grading path is introduced; the expansion stays
  inside the existing `python-programming` course.
- Payments, paid internship enrollment, certificate issuance, and public registration
  remain disabled; none of this work changes those flags or Railway variables.
- No destructive database operation, no bulk edit of existing rows, and no change to
  already-published content is permitted by the infrastructure (enforced in code, not
  just by convention).
- Correct option position is rotated across a topic's ten MCQs (not always the first
  option), correcting the content-quality issue recorded in
  [`CONTENT_QUALITY_REPORT.md`](./CONTENT_QUALITY_REPORT.md).

## Per-topic authoring schema (identical for all 150 planned topics)

Every topic â€” existing or new â€” carries the same fields, validated by
`apps.courses.curriculum_expansion.validate_expansion_modules` before anything is
written:

| Field | Maps to |
| --- | --- |
| `introduction` | `ContentBlock` (`PARAGRAPH`) |
| `definition` | `ContentBlock` (`DEFINITION`) |
| `objectives` (â‰¥3) | `ContentBlock` (`NUMBERED_LIST`) |
| `syntax` | `ContentBlock` (`SYNTAX`) |
| `real_world` | `ContentBlock` (`REAL_WORLD_EXAMPLE`) |
| `common_mistake` | `ContentBlock` (`COMMON_MISTAKE`) |
| `best_practices` | `ContentBlock` (`TIP`) |
| `note` | `ContentBlock` (`NOTE`) |
| `summary` | `ContentBlock` (`SUMMARY`) |
| `examples` (exactly 3: beginner/intermediate/real-world) | `CodeExample` rows + 2 extra `ContentBlock` (`CODE`) rows for the worked examples beyond the first |
| `interviews` (exactly 15, distinct) | `InterviewQuestion` rows |
| `exercises` (exactly 3) | `PracticeExercise` rows |
| `mcqs` (exactly 10, four options each) | `Assessment` + `MCQQuestion` + `MCQOption` rows |

This yields, per topic: **13 content blocks, 3 code examples, 15 interview questions,
3 practice exercises, 1 assessment with 10 MCQs and 40 options.** Every code example
and exercise solution is executed in an isolated local subprocess (`python -I -c`,
timeout-bounded) and its output compared against the stored `expected_output` before
being added to the data file â€” file operations use `tempfile`, database/network/
concurrency examples use local, isolated fixtures only; no production service or
credential is ever touched during authoring or validation.

## Final curriculum scope: 35 modules, 150 topics

The table below gives each module's **original requested number** (1-35, used as the
`number` key in `python_curriculum_v1_1.py` for traceability â€” do not renumber it),
its topic list, and a **recommended learning order** column showing where it fits
pedagogically. All 35 modules are required; none are omitted. Draft module
`display_order` is assigned sequentially as each module is authored and applied â€” it
does not need to match the learning-order column while content stays unpublished;
before any module is published, an editorial pass sets its final `display_order`
exactly as already done for the reviewed Beginner tier.

| # | Learning order | Module | Tier | Topics (target count) |
| ---: | ---: | --- | --- | --- |
| 1 | 1 | Python Introduction and Installation | Beginner | 3: What is Python and Installing the Interpreter; Setting Up an Editor, IDE, and the REPL; Running Your First Python Script |
| 2 | 2 | Variables and Data Types | Beginner | 4: Variables and Assignment; Numeric Types (int, float, complex); Booleans and None; Type Conversion and Casting |
| 3 | 3 | Operators | Beginner | 5: Arithmetic and Assignment Operators; Comparison and Logical Operators; Bitwise Operators; Operator Precedence and Associativity; Identity vs. Equality (`is`/`in`) |
| 4 | 4 | Conditional Statements | Beginner | 5: if/elif/else Statements; Nested and Ternary Conditionals; match-case Structural Pattern Matching; Short-Circuit Evaluation; Truthy/Falsy Values |
| 5 | 5 | Loops | Beginner | 5: for Loops and range(); while Loops and Loop Control; Nested Loops and Loop Patterns; enumerate() and zip(); Infinite Loops, Sentinels, and Performance |
| 6 | 6 | Strings | Beginner | 6: Creation/Indexing/Slicing; Common String Methods; String Formatting (f-strings); Unicode and Encoding Basics; Advanced String Processing; Immutability and Performance |
| 7 | 7 | Lists | Beginner | 5: Creation/Indexing/Slicing; List Methods and Mutability; Sorting and Searching; Nested Lists and Matrices; Copying Lists and Common Pitfalls |
| 8 | 8 | Tuples | Beginner | 3: Creation and Immutability; Packing, Unpacking, and Methods; Named Tuples |
| 9 | 9 | Sets | Beginner | 3: Creation and Core Operations; Set Methods and Mathematical Operations; Frozensets and Use Cases |
| 10 | 10 | Dictionaries | Beginner | 5: Creation and Access; Methods and Iteration; Nested Dictionaries; Views, defaultdict, Counter; Merging and Comparing |
| 11 | 12 | List, Set and Dictionary Comprehensions | Intermediate | 3: List Comprehensions; Set and Dictionary Comprehensions; Nested and Conditional Comprehensions |
| 12 | 13 | Functions and Recursion | Intermediate | 6: Defining/Calling Functions; Default/Keyword/Variable-Length Arguments; Return Values; Docstrings/Annotations/Design; Recursion Fundamentals; Recursive Problem Solving |
| 13 | 14 | Scope and Namespaces | Intermediate | 3: **Local, Global, and Nonlocal Scope (authored)**; The LEGB Rule in Practice; Closures and Enclosing Scope in Depth |
| 14 | 15 | Lambda, Map, Filter and Reduce | Intermediate | 3: Lambda Expressions; map() and filter(); functools.reduce() |
| 15 | 16 | Modules and Packages | Intermediate | 5: **Creating and Importing Modules (authored)**; The Standard Library Tour; Packages and `__init__.py`; Relative vs. Absolute Imports; Namespace Packages and Module Design |
| 16 | 17 | Virtual Environments and pip | Intermediate | 3: Why Virtual Environments Matter; Creating and Activating a venv; Managing Dependencies with pip/requirements.txt |
| 17 | 18 | Exception Handling | Intermediate | 5: **Handling Exceptions (authored)**; The Built-in Exception Hierarchy; Raising/Chaining/Custom Exceptions in Depth; try/finally and Context Managers; Validating Input Data |
| 18 | 19 | File Handling | Intermediate | 5: **Reading and Writing Files (authored)**; File Paths with pathlib; Binary Files and Buffered I/O; File Modes/Seeking/Appending in Depth; Temporary Files and Directories |
| 19 | 20 | Working with CSV and Excel Files | Intermediate | 3: CSV Files with the csv Module; Excel Files with openpyxl; Data Cleaning and Transformation Basics |
| 20 | 21 | Shallow Copy and Deep Copy | Intermediate | 3: References and Mutability; Shallow vs. Deep Copy with the copy Module; Copying Custom Objects (`__copy__`/`__deepcopy__`) |
| 21 | 22 | Object-Oriented Programming (OOP) | Intermediate/Advanced | 8: Classes and Objects; Constructors and Instance Attributes; Class/Static Methods and Properties; Inheritance and Overriding; Polymorphism and Duck Typing; Encapsulation and Access Modifiers; Dunder Methods and Operator Overloading; Abstract Base Classes |
| 22 | 23 | Iterators and Generators | Advanced | 3: The Iterator Protocol; Generator Functions and yield; Generator Expressions and itertools |
| 23 | 24 | Decorators | Advanced | 3: Functions as First-Class Objects; Writing and Applying Decorators; Decorators with Arguments and functools.wraps |
| 24 | 25 | Regular Expressions (RegEx) | Advanced | 4: RegEx Syntax and the re Module; Matching/Searching/Substitution; Groups/Lookahead/Practical Patterns; Compiling Patterns and Pitfalls |
| 25 | 26 | Date and Time | Advanced | 4: The datetime Module; strftime/strptime; Time Zones and the time Module; Measuring Elapsed Time with timeit |
| 26 | 27 | Type Hinting and Annotations | Advanced | 3: Basic Type Hints; Typing Module Constructs (Optional/Union/List/Dict); Static Type Checking Concepts |
| 27 | 28 | Logging in Python | Advanced | 3: The logging Module Basics; Log Levels/Handlers/Formatters; Configuring Logging for Applications |
| 28 | 29 | Testing and Debugging | Advanced | 5: Unit Tests with unittest; Testing with pytest; Mocking and Fixtures; Debugging with pdb; Assertions and Defensive Programming |
| 29 | 30 | Python Memory Management | Advanced | 3: References and Reference Counting; Garbage Collection and Cyclic References; Memory Profiling Basics |
| 30 | 31 | Multithreading and Multiprocessing | Advanced | 4: Threads and the GIL; The threading Module; The multiprocessing Module; asyncio Basics |
| 31 | 32 | JSON and REST API Integration | Advanced | 4: Working with JSON; Consuming REST APIs with requests; Building a Simple API Client; Error Handling and Authentication |
| 32 | 33 | Python with MySQL | Advanced | 4: Connecting with a Python Driver; Executing Queries and Handling Results; Parameterized Queries Safely; Simple Schemas and ORM-Style Patterns |
| 33 | 34 | Git and GitHub for Python Developers | Professional practice | 4: Git Basics for Python Projects; Branching/Merging/Pull Requests; Collaborating on GitHub and .gitignore; READMEs and Commit Messages |
| 34 | 35 | Data Structures and Algorithms using Python | Advanced | 12: Complexity and Big O; Arrays and Strings; Stacks and Queues; Linked Lists; Hashing; Searching Algorithms; Sorting Algorithms; Recursion and Backtracking; Trees and BSTs; Heaps and Priority Queues; Graphs and Traversal; Greedy/DP/Two-Pointer/Sliding-Window |
| 35 | 36 | Real-World Projects | Capstone | 3 orientation topics (Planning a Project; Structuring a Multi-File Application; From Prototype to Production) **+ 10 real-world projects** (below) |

Topic count check: 3+4+5+5+5+6+5+3+3+5+3+6+3+3+5+3+5+5+3+3+8+3+3+4+4+3+3+5+3+4+4+4+4+12+3 = **150 topics**,
meeting the "at least 150" target exactly at this design point. At 15 interviews, 10
MCQs, 3 examples, and 3 exercises per topic, 150 topics yield exactly **2,250 interview
Q&As, 1,500 MCQs, 450 code examples, and 450 practice exercises** â€” the targets in
section 2 of the request are calibrated to this exact per-topic schema, not independent
quotas, and are **not** permission to pad topics with repetitive filler; each topic's
content must be genuinely distinct and technically accurate.

### Module-level mini projects and the 10 real-world projects

Every module gets exactly one mini project on completion (35 mini projects total),
using the optional `projects` list already supported by `curriculum_expansion.py`
(`apps/projects/models.py::MiniProject`, created unpublished, course-scoped). Module
35 ("Real-World Projects") additionally hosts the 10 required real-world project
categories as larger `MiniProject` records:

1. Student Management System
2. Expense Tracker
3. Library Management System
4. Inventory Management System
5. Banking System using OOP
6. Quiz and Assessment Application
7. Python and MySQL Employee Management System
8. CSV and Excel Data Processing Application
9. REST API Integration Application
10. Complete Python Capstone Project

Each real-world project is authored with: overview, business requirements, functional
requirements, technology stack, folder structure, implementation steps, input/output
examples, testing requirements, deliverables, evaluation criteria, and reference
implementation guidance â€” authored as the project's `description`/`instructions`/
`expected_result`/`requirements` fields, consistent with the existing `MiniProject`
model (no new fields are required).

### Study materials

Topic-wise study notes, revision notes, and syntax cheat sheets are added using the
existing `StudyMaterial` model (`EXTERNAL_LINK` or uploaded-file resource types),
added per topic once its tutorial content is authored, reviewed, and ready for import.
Downloadable materials continue to use the existing authenticated, ownership-checked
download workflow; no new public file-serving path is introduced.

## Mapping existing content into the final syllabus (no destructive restructuring)

The existing published course groups content more coarsely than the new 35-module
taxonomy (for example, `python-reusable-code` bundles "Lists and dictionaries" into
one topic, while the new taxonomy gives Lists, Tuples, Sets, and Dictionaries their
own modules). Reconciling this without touching published data uses a **versioned,
additive mapping**, not a renumbering of existing rows:

- The 3 existing published modules and 9 published topics are **kept exactly as they
  are** â€” same IDs, same `display_order` (1-3), same content, still published. They
  remain the course's original Beginner entry point and are never merged, renamed, or
  reordered.
- Each of the 35 new-taxonomy modules is created as its **own new, unpublished**
  `Module` row (not a rename or split of an existing one), even where its subject
  overlaps with existing content (for example, the new "Conditional Statements" module
  goes beyond the existing `decisions-with-if` topic to cover nested/ternary/match-case
  conditionals). This satisfies "do not omit any module" and "avoid unnecessary
  duplication" simultaneously: new modules build on and extend what already exists
  rather than re-teaching identical material.
- The blueprint's per-module topic lists above are written to avoid re-covering
  existing Beginner material verbatim; where a new module's first topic would
  otherwise duplicate existing content closely, authors should link back to the
  existing topic in the lesson's introduction rather than repeat it.
- Once all (or a reviewed subset of) the 35 new modules are authored and ready for
  publication, an explicit, separate editorial/admin step sets each new module's
  final `display_order` (and, if desired, the existing 3 modules' order) so the
  published course reads in the learning-order sequence above. This is a `display_order`
  field update on draft (never on already-published) rows, which `curriculum_expansion.py`
  does not need to perform automatically â€” it is a deliberate, reviewed, one-time
  administrative action per the "draft-first publication workflow" requirement, not an
  automatic or silent reorder.
- No existing published module/topic is ever deleted, merged, or reparented. No
  student's completed-topic history, bookmark, or internship eligibility can be
  affected by adding new, unpublished modules, because the publication/progress APIs
  only ever consider published rows (enforced in `apps/courses/services.py` and
  `apps/learning/services.py`, unchanged by this work).

## Rollout strategy (milestone-based, per `AGENTS.md`)

Content is authored and applied in batches, tracked module-by-module (never topic-by-
topic sign-off) in the progress manifest:

1. **V1.1.0 â€” Infrastructure, full blueprint, and schema upgrade (complete).** The
   `curriculum_expansion` engine (now validating `definition` and `best_practices`
   alongside the original fields), the `expand_python_curriculum` command, this
   35-module blueprint, and 4 authored/verified pilot topics across 4 modules
   (`exception-handling` #13, `file-handling` #14, `python-modules-and-packages` #12,
   `python-scope-and-namespaces` #27).
2. **V1.1.x â€” Remaining modules, authored in logical-order batches.** For each
   remaining module: author its topic content into `python_curriculum_v1_1.py`
   (`NEW_MODULES`), execute and verify every example/exercise locally, validate with
   `--validate-only`, review with `--preview`, apply with `--apply` against the test
   database, run the full backend suite, and update the progress manifest. Batches
   proceed without per-topic approval requests, per the request; the manifest and
   `DEVELOPMENT_STATUS.md` record real, verified progress after each batch so a new
   session can resume without re-authoring finished work or re-claiming unfinished
   work as done.
3. **Publication is always separate, explicit, and per-module.** A module/topic is
   published only after its own editorial content-quality review (mirroring
   `CONTENT_QUALITY_REPORT.md`), with `validate_publication`'s course-specific
   hierarchy check extended to recognize each module as it becomes publish-ready.
   Unpublished modules are already safely ignored by that check today.
4. Each batch re-runs the full backend test suite, Django checks, and
   migration-consistency checks, plus `git diff --check` before any commit is
   considered, and updates `DEVELOPMENT_STATUS.md` with actual results.

## What this delivery does and does not include

- Included: this 35-module blueprint; the upgraded, transactional, idempotent,
  additive expansion engine (13-block-per-topic schema, `definition` +
  `best_practices` fields); the `expand_python_curriculum` command; 4 authored and
  verified topics across 4 modules; the progress manifest; and an automated test
  suite covering validation, additive/idempotent multi-module apply, conflict
  protection, and transactional rollback.
- Not included yet: authoring the remaining 146 planned topics, the 35 mini projects
  and 10 real-world projects, study materials, any publication of new content, any
  change to the existing Beginner tier, and any frontend change (none is needed yet,
  since new content is invisible until published and the frontend already renders
  whatever modules/topics the API returns â€” all production educational content
  continues to come from Django REST APIs and MySQL, never hardcoded in React).
