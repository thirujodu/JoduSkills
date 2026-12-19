# JoduSkills Development Status

## Student Mini Project discovery (2026-12-18)

**Status: Implemented locally. Real published project visibility was verified in the anonymous student experience; no commit, push, or deployment was made.**

- Added the database-backed `/projects` page with course and difficulty filters, a homepage Featured Mini Projects section, and shared project cards linking to dedicated project details. The existing course Mini Projects tab uses the same published project data.
- The public project list excludes drafts and projects whose course is unpublished; anonymous learners only see free-course projects. Existing paid internship project workflows remain separate.
- Verified the local database-backed student pages with two existing published Python course projects: homepage feature cards, course Mini Projects tab, project detail, filters, and a filtered empty state. No project records were created or changed for this visibility work.
- Added an Admin CMS regression proving a new draft is absent from the public list and appears after publication. The shared browser has no authenticated Admin session, so the Admin UI Add Project → Publish sequence was not repeated against the existing database; prior isolated browser QA used synthetic records.

### Verification

- Focused public-project and Admin publishing regressions — **4 passed**; Django system checks passed.
- Broader `apps.projects.tests apps.courses.test_admin_cms` selection — **54 tests run, 53 passed, 1 failed** in `test_unpublish_and_restore_preserve_immutable_published_history` because the course detail response lacked `ever_published`. This is outside the project visibility/publishing paths changed here.
- `npm.cmd run lint` — passed.
- `npm.cmd run build` — passed.
- Browser verification covered the homepage, course project tab, real project details, and all-project filters using existing database content. Admin UI verification remains limited by the unavailable authenticated browser session.

## Course-level Mini Projects (2026-12-18)

**Status: Implemented locally and verified with targeted backend tests, frontend lint/build, migration checks, and an isolated browser workflow. No commit, push, or deployment was made.**

- Removed Projects from the Topic Editor and added a dedicated Mini Projects section to Course Studio. The document-style editor supports all requested project fields, optional prerequisites, Markdown paste, JSON import, preview, drafts, publishing, search, difficulty filters, reordering, and delete controls.
- Reused `MiniProject` and the existing Admin/public APIs. Published edits remain staged until explicitly republished; drafts stay private. Existing project IDs and topic relationships are preserved. Course-level projects remain optional and are not generated automatically.
- Added the student course Mini Projects tab and dedicated detail page, including requirements, steps, code examples, outputs, attachments, and a collapsed sample-solution disclosure. Empty optional learning-resource tabs remain editable in Admin but hidden from public learning pages.
- In isolated SQLite browser QA, created a synthetic draft with Markdown paste, verified title/assets in preview, imported the supported JSON format, saved and published it, opened the public course card and detail page, and confirmed the sample solution starts collapsed. Saved an edit and verified the old public description remained until republishing; after republishing the new description appeared. Unpublishing removed the card and made the direct detail route return “Project not found.” The pre-existing synthetic topic remained in the course, the Topic Editor showed no Projects tab, and the internship page loaded without project-related changes.
- QA used only synthetic content and disposable SQLite/media data. After a Course Studio screenshot showed HTTP 500, confirmed that `projects.0003` was pending on the configured local MySQL database and applied that single additive migration; the prerequisite course migrations were already applied. The four existing MiniProject IDs were identical before and after, and no project or student rows were changed. This was a local migration only, not a production release.

### Verification

- `python manage.py test apps.projects.tests apps.courses.test_admin_cms --settings=config.cms_qa_settings` — **53 passed**.
- `python manage.py test apps.courses.test_publication_workflow --settings=config.cms_qa_settings` — **8 passed**.
- `python manage.py test apps.courses.test_topic_editor --settings=config.cms_qa_settings` — **16 passed; 2 MySQL-only autocommit tests skipped under SQLite**.
- Django system checks passed; `makemigrations --check --dry-run` reported **no changes detected**.
- After applying `projects.0003` locally, `showmigrations` confirmed it applied and the authenticated Python-course Admin project-list API returned **HTTP 200** with its 4 existing rows.
- `npm.cmd run lint` — passed; `npm.cmd run build` — passed.
- `git diff --check` — passed; Git emitted only the existing frontend package-manifest LF-to-CRLF notices.
- Browser verification used a disposable synthetic SQLite course/admin/topic fixture. Internship route rendering was checked, but no internship enrollment or payment workflow was exercised.

## Transaction-safe topic editor preview validation (2026-12-18)

**Status: Fixed locally; verified with focused tests, read-only MySQL autocommit requests, and an isolated browser workflow. No application database records were changed; no commit or deployment was made.**

- Confirmed preview validation only reads existing resource rows. It now loads those rows without `select_for_update`; the shared validation helper retains locking by default, so topic saves continue to lock inside `transaction.atomic()`. Publication continues to use its existing transactional locks.
- Added `TransactionTestCase` regressions for valid and invalid preview requests under MySQL autocommit, including assertions that preview does not create resources or audit records.
- Directly exercised the preview view against local MySQL in autocommit mode: valid content returned HTTP 200 and invalid content returned HTTP 400. The application database was queried read-only. Running the MySQL `TransactionTestCase` suite itself was blocked because the configured MySQL account cannot create an isolated test database; the regressions therefore ran as skipped under SQLite.
- In the disposable browser fixture, Save Entire Topic → Preview → Publish Updates succeeded. The public learning page rendered the reviewed tutorial, and `/api/v1/topics/1/content/` returned the published block with HTTP 200.

### Verification

- `python manage.py test apps.courses.test_topic_editor --settings=config.cms_qa_settings` — **16 tests passed; 2 MySQL-only autocommit regressions skipped on SQLite**; Django system checks passed.
- MySQL read-only preview view checks — valid **200**, invalid **400**, `autocommit=True`.
- Public content API — **200**, published tutorial body verified.
- The browser workflow and writes used only the disposable SQLite fixture with synthetic course/editor data. No existing content, learner records, or publication flags were changed.
- Limitation: the configured MySQL test account lacks permission to create the isolated test database required by Django's `TransactionTestCase` runner. Do not treat the direct read-only MySQL checks as a substitute for a full MySQL test-suite run.

## Publishing updates to existing published topics (2026-12-18)

**Status: Implemented locally and verified with a regression test and an isolated browser workflow. No application database records were changed; no commit, push, or deployment was made.**

- Reproduced the exception while publishing a saved tutorial update alongside an optional draft assessment with no questions. `TopicEditorPublishView.post` set the assessment published and `row.full_clean()` raised Django `ValidationError`; with DRF's default exception handler this surfaced as HTTP 500. The configured project handler already maps this validation error to HTTP 400.
- The publication endpoint now translates model validation errors into DRF validation errors, retaining its atomic rollback. The editor excludes incomplete optional assessments from the review selection, explains that they remain drafts, and distinguishes unexpected HTTP 5xx failures from validation errors. Required-assessment checks remain server-enforced.
- Added regressions for invalid explicit assessment publication and rollback/history preservation, plus publishing a tutorial while an optional incomplete assessment remains draft.
- In the isolated browser, edited and saved the existing published topic, previewed the saved draft, and published the reviewed tutorial update. Publication returned HTTP 200; the guest student page rendered the new tutorial text, while the empty assessment remained unpublished and no assessment question content was exposed.

### Verification

- `python manage.py test apps.courses.test_topic_editor --settings=config.cms_qa_settings` — **14 tests passed**; Django system checks passed.
- `npm.cmd run lint` — passed.
- `npm.cmd run build` — passed.
- `git diff --check` — passed; Git emitted only the existing package-manifest LF-to-CRLF notices.
- The browser workflow used an isolated temporary SQLite database and synthetic admin/course/topic records. The project database and learner records were not modified. Pylance still reports the two pre-existing unused-symbol warnings for `Module` and `request` in `topic_editor.py`.
- **Next:** continue with the next owner-directed development milestone; production learner writes and remaining deployment-readiness checks are still unverified.

## Complete Course Topic Listing and Canonical Ordering (2026-12-18)

**Status: Implemented locally and verified with targeted backend tests, frontend checks, and an isolated browser fixture. No application database records were changed; no commit, push, or deployment was made.**

- Confirmed the generic Admin topics API remains paginated at 20 records: local course 1 returned `count=78`, 20 results, and a next page; its course-scoped Admin endpoint returned all 78 active topics. The underlying course had 108 rows, including 30 soft-deleted topics. Global pagination was not changed.
- Admin topic loading now follows all module-topic pages and uses the complete course-scoped list for course-wide operations, search, validation, and duplicate checks. The Admin preview uses server-provided canonical topic ordering and honors the requested topic ID exactly.
- Unified course-wide topic ordering across Admin, full-course preview, and public learning navigation. Module reorder retains its requested course-wide slots while preserving other modules' relative positions. Existing topic IDs and learner history remain unchanged.
- In the isolated browser fixture, the Admin preview displayed all 50 topics across two modules and opened requested draft Topic 50. The learner page exposed 45 published topics, found Topic 45 through search, returned no result for draft Topic 46, and navigated Previous/Next from Topic 45 to 44 and back to 45.

### Verification

- Five targeted backend regressions passed, including pagination boundaries, cross-module ordering, draft/public visibility, and preservation of learner progress. Django system checks passed.
- `npm.cmd run lint` — passed.
- `npm.cmd run build` — passed.
- `git diff --check` — passed after this documentation update; Git emitted only the existing package-manifest LF-to-CRLF notices.
- Browser verification used only a disposable SQLite database with synthetic course, topics, and accounts. No existing application records or publication flags were changed.

## Duplicate-safe Bulk Add Topics (2026-12-18)

**Status: Implemented locally and verified with focused backend tests and frontend checks. No application database was changed; no commit, push, or deployment was made.**

- Added server-side topic-name normalization for recognized numbered-list prefixes and repeated whitespace, plus an authoritative preview classifying new, existing, repeated, and invalid entries. Existing title and slug conflicts are checked across the selected course, including its other modules.
- Both course-wide and module-specific topic screens now require preview before the administrator can choose **Skip duplicates and add new topics**. Creation reclassifies under a course lock, creates only new valid draft topics, preserves existing records and learner history, and retains internal module and display-order handling.
- The result reports created, skipped, and failed counts; successful creation refreshes the topic list and dashboard statistics.

### Verification

- Four focused bulk-topic regressions passed, covering numbered titles, mixed new/existing/repeated/invalid entries, cross-module slug conflicts, repeated submissions, and duplicate-only submissions. Django system checks passed.
- The broader Admin CMS and flat-topic test selection ran 49 tests: 47 passed; two non-bulk flat-topic tests received HTTP 429 responses from request throttling.
- `npm.cmd run lint` — passed.
- `npm.cmd run build` — passed.
- `git diff --check` — passed (Git emitted the existing package-manifest LF-to-CRLF notices). No browser walkthrough was performed.

## Document-style Topic Editor (2026-12-18)

**Status: Implemented locally and browser-verified with isolated SQLite QA data. No application data was changed; no commit, push, or deployment was made.**

- Replaced the form-heavy topic workspace with a compact sticky editor header, inline formatted document blocks, contextual insertion and block controls, a compact formatting toolbar, collapsible block library and Settings drawer, secondary JSON actions, and the Tutorial/Examples/Interview Q&A/Practice/MCQs/Materials tabs.
- Reused the existing Markdown parser, validated import preview, student lesson/resource renderers, and code renderer with copy controls. Added editor undo/redo and preserved the single transactional Save Entire Topic workflow.
- Added a topic-level review confirmation. Published topic fields, edits to published resources, and removals of published resources remain staged in audit records while the existing student-visible version stays live. Selected, server-validated publication applies the staged changes and safely archives reviewed removals.
- In the isolated browser, edited a block inline; pasted and previewed a tutorial containing headings, paragraphs, lists, a table, Python code, and a quote; reordered and deleted blocks; checked undo/redo, Settings, Preview, and mobile layout; saved the topic; verified the old published title and lesson blocks remained live; then confirmed review and published the new topic content. The mobile document width matched the viewport without horizontal overflow.

### Verification

- `python manage.py test apps.courses.test_topic_editor --settings=config.cms_qa_settings` — **12 tests passed**; Django system checks passed.
- `npm.cmd run lint` — passed without warnings.
- `npm.cmd run build` — passed.
- `git diff --check` — passed; Git reported existing LF-to-CRLF notices for the frontend package manifests.
- Browser writes were confined to isolated temporary QA databases and synthetic admin/course/topic records; no learner records or shared databases were touched.

## Admin dashboard publication statistics (2026-12-18)

**Status: Implemented locally and verified with targeted backend and frontend checks. No application data was changed; no commit, push, or deployment was made.**

- Added database-backed counts for all topics, published topics, draft topics, student-visible topics, and topics hidden by course/category parent visibility. Published and draft counts are mutually exclusive and sum to total; parent-hidden is a subset of published. Flat student topic lists do not require the internal module publication flag.
- Added a course-wise summary with total, visible and draft topic counts plus content readiness validated against all current course content, including drafts.
- Course publication now requires an explicit topic ID selection and validates that selection before changing publication flags. Only selected topics and their parent modules are activated; unselected topics remain drafts. Publishing an invalid or unselected topic does not expose it on student curriculum pages. Draft topics are routed through the reviewed topic editor when publishing individually.
- Added dashboard-stat refreshes after topic creation, deletion, publication/unpublication, course publication changes, and complete-course import. Replaced mojibake currency and separator characters with formatted INR and valid separators.
- Added regressions for disjoint topic counts, parent-hidden vs student-visible topics, selected-topic validation, preserving unselected drafts, and excluding draft topics from the public curriculum and content endpoint.

### Verification

- Focused backend suites (`apps.core.tests`, Admin CMS, flat topics, publication workflow, and topic editor) — **73 tests passed**; Django system checks passed.
- `npm.cmd run lint` — passed.
- `npm.cmd run build` — passed.
- Browser verification was not performed for this change.

## Visual block-based Course Studio topic editor (2026-12-17)

**Status: Implemented locally and browser-verified with an isolated SQLite QA database. No production data was changed; no commit, push, or deployment was made.**

- Added the full-page nested topic editor with a searchable block library, one-save bulk editing, Markdown paste/import, complete-topic JSON import/export, inline block editing/duplication/deletion/reordering, integrated resource tabs, and reviewed-content publishing.
- Verified in the browser: pasted a 10-block Markdown tutorial (headings, paragraphs, bullet/numbered lists, table, quote, and fenced Python); edited code, duplicated and deleted a block, reordered blocks, added an interview question and a valid four-option MCQ, saved once, refreshed, and confirmed the saved topic persisted.
- Fixed new-assessment preview validation: nested MCQ questions are validated without requiring an unsaved parent foreign key; the save transaction still validates the question against its saved assessment. Added a regression test for preview and bulk save.
- Fixed student rendering so list blocks do not repeat their body text before the list, and lowercase Python code blocks use a `.py` label.
- Browser-tested complete-topic JSON import with the `format_version: 1` schema and required collections; validation succeeded. The Export JSON action displayed its success feedback, but the browser harness did not expose a download event, so the downloaded file itself was not independently inspected.
- Previewed the topic using the existing learning components. After explicitly reviewing and publishing the 10 blocks, interview question, and MCQ, the learner page showed the updated curriculum, and the interview and assessment tabs displayed the new resources.
- Confirmed the published legacy code example remained published, the unrelated draft code example remained unpublished, and the synthetic learner's `IN_PROGRESS` topic record remained intact. The browser test did not submit an assessment attempt or write learner progress.
- Captured browser screenshots of the editor, student-view preview, student learning page, and rendered multi-line Python code.

### Verification

- `python manage.py test apps.courses.test_topic_editor apps.courses.test_publication_workflow` — **18 tests passed**; Django system checks passed.
- Frontend lint and production build — passed.
- Markdown parser smoke check — passed, including paragraph parsing and fenced-code indentation.
- `git diff --check` — passed; Git reported existing LF-to-CRLF notices for the frontend package manifests.
- All browser writes were limited to the isolated QA database and synthetic accounts/resources.

## Dynamic Course Studio publication validation (2026-12-17)

**Status: Implemented locally and verified with automated tests and an isolated SQLite browser QA database. No production data was changed; no commit, push, or deployment was made.**

- Normal CMS publication readiness is generic and database-driven across courses. Python seed-content expectations remain separate from normal publication checks; module names, topic slugs, fixed positions, and exact resource counts no longer constrain publication.
- Validation checks required content, valid parent-child relationships, assessments, and positive unique sibling display orders. Validation errors are returned as individual actionable messages linked to the affected Course Studio resource.
- For courses with publication history, publication retains existing published resources and learner records. New resources require explicit CMS approval; unrelated draft resources remain unpublished.
- Hard deletion normalizes sibling display orders in the same transaction, preserving the existing rows and their intended ordering while closing gaps.
- Browser-tested the isolated Python-slug course: added and reordered topics, deleted a draft content block and verified its sibling order closed from 3 to 2, explicitly approved new curriculum, validated, and republished successfully. Earlier validation also displayed the duplicate-order issue with a working link to the affected topic.
- The student page displayed the updated module, topics, and published lesson blocks. The existing synthetic learner enrollment and `IN_PROGRESS` topic record remained present after republishing. Invalid assessment/content readiness remains covered by backend regression tests.

### Verification

- Full `python manage.py test` — **182 tests passed**.
- `python manage.py check` — passed; `python manage.py makemigrations --check --dry-run` — no changes detected.
- `npm.cmd run lint` and `npm.cmd run build` — passed.
- `git diff --check` — passed; Git reported existing LF-to-CRLF notices for the frontend package manifests.
- Browser verification used only the isolated SQLite QA database and synthetic learner/admin accounts. No production learner writes or database changes were made.

## Local migration and live-browser continuity check (2026-12-17)

**Status: Pending migrations were applied to the local MySQL development database; no course publication or curriculum data was changed.**

- Applied `courses.0003_course_coming_soon_status` and `courses.0004_alter_topic_options_topic_course_display_order`.
- `python manage.py check` passed after migration; course migration state is fully applied.
- The public course API currently lists Java Programming. Python Programming remains DRAFT and is not publicly accessible. MySQL Database Management remains DRAFT.
- Java Programming is PUBLISHED, but it has no published modules or topics in the live database. The `/learn/java-programming` browser route loads successfully and reports that the course has no published topics.
- Python Programming direct-detail and curriculum APIs return 404 while it remains DRAFT. No publication command was run during this continuity check.
- Browser auth-refresh requests continued to encounter the configured rate limiter; no throttling or authentication protection was changed.

## Final CMS and learning-platform audit (2026-12-16)

**Status: Local implementation stabilized and verified with the isolated MySQL test database. No production data was changed; no commit, push, or deployment was made.**

- Confirmed that CMS category, course, module, topic, content block, code example, interview question, practice exercise, study material, assessment, MCQ question, and mini-project APIs have list/create and detail/update/delete routes. The shared CMS forms and course builder expose the corresponding controls; publication and ordering use separate endpoints where supported.
- Added a server-side guard preventing new MCQ questions from changing an assessment with publication history. Administrators must duplicate that assessment to make a draft revision. New questions on a draft assessment remain available, including for a new draft assessment under an existing course.
- Confirmed new modules, topics, resources, and assessments can be staged on an existing published course without changing its identity. New resources remain unpublished until parent checks and explicit publication. Existing published resource records and learner history remain protected.
- CMS access is role-based; a staff flag alone does not grant student CMS permissions. Paid-course learning and project access, public draft-resource filtering, guest practice grading, and private student endpoints have automated regression coverage.
- Safe deletion protects courses and curriculum referenced by learner progress, bookmarks, assessment attempts, internship records, payments, or certificates. Course deletion requires a preview and title confirmation; blocked courses can be archived.

### Verification

- Final `python manage.py test` — **167 tests passed** using the isolated MySQL test database; Django system checks passed.
- Focused regression for the published-assessment question guard — **1 test passed**.
- `python manage.py makemigrations --check --dry-run` — no changes detected.
- `npm.cmd run lint` — passed without warnings.
- `npm.cmd run build` — passed.
- `git diff --check` — passed.
- Browser verification (local Vite + Django):
  - `/courses` displayed the two public courses and guest-facing **Start learning** actions.
  - `/learn/python-programming?topic=2` opened a lesson directly while logged out, with course content and guest-practice UI. No production curriculum was added or changed.
  - The lesson page had no horizontal overflow at desktop (1425px), tablet (753px), or mobile (375px) viewport widths.
  - Unauthenticated `/admin-dashboard` redirected to the standalone `/admin-login` portal, which displayed no public navigation or welcome modal.
- No authenticated administrator session was available, so browser verification of CMS CRUD, publication workflows, and admin/tablet/mobile layouts could not be completed. Automated API regressions cover representative lifecycle, permissions, publication, deletion, and history cases, but do not constitute a manual browser CRUD pass for every CMS resource.
- The shared logged-out browser emitted an HTTP 401 console error during session restoration; the unauthenticated route still redirected correctly. No new authenticated refresh/CSRF failure was reproduced, and the URL for that console-only 401 was not captured.
- The first-visit modal was not retested in a fresh browser profile in this audit. Guest learning was verified in the existing browser profile, which already contained guest-practice storage.

## Safe curriculum revisions for previously published courses (2026-12-16)

**Status: Implemented locally and verified against an isolated MySQL test database. No production data was changed; no commit, push, or deployment was made.**

- Draft courses can be edited in the Course Builder even when they have prior publication history. A published course now offers **Unpublish to edit**; its identity, slug, existing module/topic IDs, enrollments, bookmarks, progress, and assessment attempts are retained.
- Administrators can add new modules, topics, lesson blocks, examples, interview questions, exercises, materials, projects, and draft assessments to an existing published course without changing its identity. New resources remain unpublished and are visible only after parent checks and explicit publication. Archived courses must be restored before adding curriculum.
- Previously published resources cannot be edited in place. New questions cannot be added to an assessment with publication history because that would change its historical question set; duplicate the assessment to create a draft revision. Existing learner attempt snapshots and results remain unchanged.
- Fixed the Publish endpoint: it previously validated and changed only the course status without applying the validated publication set. It now activates validated draft resources transactionally. Generic courses include optional draft assessments in that set, so those assessments become public only after successful validation and explicit publication.
- Added an end-to-end CMS regression covering publish/unpublish/republish on the same course, all supported new resource types, unpublished visibility, protected in-place lesson and assessment edits, assessment duplication, and preservation of IDs, enrollment, bookmark, topic progress, and submitted attempt snapshots/results.

### Validation completed

- Admin CMS regression suite: **25 passed** using the isolated MySQL-backed Django test database.
- Django system check: passed.
- Migration consistency: no changes detected.
- Frontend lint: passed.
- Frontend production build: passed.
- Python syntax checks: no errors in `admin_views.py`, `services.py`, or `test_admin_cms.py`.
- No authenticated browser walkthrough was performed; UI behavior remains to be confirmed through the local admin portal.

## Course publication validation message deduplication (2026-12-16)

**Status: Fixed locally. No existing course data was changed; no commit, push, or deployment was made.**

- Reproduced the duplicate messages in an isolated CMS test: both the validate endpoint and Publish readiness checks reported the missing-module and missing-topic errors twice.
- The root cause was duplicate hierarchy-count validation in `validate_course_draft_readiness()` and `_validate_generic_content()`. Removed the redundant checks from the latter so each condition has one authoritative validation.
- Added regression assertions for exactly one missing-module and one missing-topic message from validation and publication responses. The same test confirms an invalid course remains a draft and that publication succeeds after its hierarchy is completed.

### Validation completed

- Focused Admin CMS publication validation test: **1 passed**.
- Django system check passed as part of the test run.
- Pylance reported no syntax errors in `services.py`.

## Admin course actions and detail editing (2026-12-16)

**Status: Implemented locally. Course and learner records were not deleted or reset; no commit, push, deployment, or production change was made.**

- Added **Edit Course Details** and **Manage Curriculum** as the first two course Actions entries. The existing editor modal is prefilled from the CMS course record; draft saves use PATCH and show **Save Changes**. Manage Curriculum opens the Builder with that course selected from its `?course=` parameter.
- Published courses and drafts with publication history expose a limited metadata editor for title, descriptions, thumbnail, language, prerequisites/outcomes, estimated duration, and display order. Slug, category, difficulty, access settings, and curriculum remain locked. The backend enforces the same allowlist and audits successful metadata updates.
- Curriculum updates for published courses continue through the existing duplicate-to-draft workflow. Drafts without publication history remain fully editable. Archived courses show an explanatory restriction; previously published drafts open the restricted metadata editor.
- Preserved the existing Preview, Publish, Unpublish, Archive, Restore, Duplicate, Export JSON, and Delete actions.

### Validation completed

- Three focused Admin CMS tests passed, including published metadata persistence through a subsequent authenticated GET, audit logging, rejection of restricted changes, and historical immutability.
- Pylance reported no syntax errors in `admin_views.py`.
- Frontend lint and production build passed.
- The shared browser was on the Admin Login page without an authenticated admin session, so no UI-level save-and-refresh walkthrough was performed. API persistence was verified in the targeted regression test.

## Editing metadata on previously published drafts (2026-12-16)

**Status: Implemented locally. Course and learner records were not changed outside isolated tests; no commit, push, deployment, or production change was made.**

- Resolved the Builder/CMS message for drafts with publication history: the course details editor now opens in restricted metadata mode instead of rejecting the whole edit.
- The backend allows and audits the same safe metadata allowlist for currently published courses and previously published drafts. Curriculum, access, and other restricted fields remain blocked; archive status remains read-only. Curriculum revision still requires duplication.
- Updated the publication-history regression test to verify metadata edits persist while curriculum changes remain rejected.

### Validation completed

- Focused publication metadata/history tests passed.
- Frontend lint and production build passed.
- UI-level browser validation remains unavailable because the shared browser has no authenticated administrator session.

## Admin Builder published-history error handling

**Status: Fixed locally. No course or learner data was changed; no commit, push, deployment, or production change was made.**

- Reproduced the Builder PATCH for course 11 using `{"status":"DRAFT"}`. The backend returned HTTP 400 with `{"detail":{"detail":["Published courses are immutable. Duplicate the course before editing."]}}`; course 11 is a draft with `ever_published=True`, so this is the intended publication-history safeguard.
- The Builder now treats historically published courses as read-only, hides draft-editing and ordering controls, and offers the supported Duplicate to edit workflow. Archived courses link back to Courses to restore them. The misleading Save Draft operation no longer sends a no-op status PATCH.
- Normalized nested API validation details into readable strings for Builder and CMS error displays, preventing the React “Objects are not valid as a React child” crash and retaining actionable backend messages.
- Investigated the separate refresh 403 without weakening CSRF or authentication. The existing client retries once after fetching a fresh CSRF token; prior local browser checks observed the CSRF retry recover, while refresh without a valid cookie correctly ends the session. No authenticated browser refresh failure was reproduced in this follow-up.

### Validation completed

- Admin CMS backend tests: **23 passed**; Django system check passed.
- Frontend lint passed.
- Frontend production build passed.
- No authenticated browser Builder walkthrough was performed in this follow-up; no frontend component-test runner is configured in the frontend package.

## Admin CMS list failures and local refresh recovery (2026-12-16)

**Status: Fixed locally. No course, student, or production data was changed; no commit, push, or deployment was made.**

- Reproduced the course-list HTTP 500 against the local MySQL database. The publication-history `EXISTS` query compared the audit-log `entity_id` collation (`utf8mb4_unicode_ci`) with a string cast using the connection collation (`utf8mb4_0900_ai_ci`), raising MySQL error 1267. The query now casts the audit ID to an integer before comparing it with the course primary key.
- Reproduced the CSRF HTTP 429: the CSRF-token utility shared the strict authentication scope of 10 requests/minute. It now uses the existing general anonymous/user throttles (30/120 per minute); login and refresh remain on the 10/minute auth scope.
- The default development API host now follows the frontend hostname (`localhost` or `127.0.0.1`) so CSRF and HttpOnly refresh cookies stay on the same local site.
- Added stable display ordering to the admin course/category lists.

### Validation completed

- Focused authentication and admin CMS tests: **30 passed**, including the retained 10/minute login throttle and repeated CSRF token access.
- Read-only requests against the actual local MySQL database returned **200** for both `/api/v1/admin/cms/courses/` (4 records) and `/api/v1/admin/cms/categories/` (1 record); the collation failure no longer occurs.
- Browser check on `http://localhost:5173` observed CSRF-token responses **200** and refresh **204** because that browser had no refresh session cookie; no CSRF 403 or CSRF 429 occurred after the fix. Authentication was not bypassed.
- Frontend lint and production build passed. No migration changes were introduced.

## Admin CMS course lifecycle and safe deletion (2026-12-16)

**Status: Implemented locally. No existing course or learner data was changed or deleted; no commit, push, deployment, or production change was made.**

- Replaced the course row's scattered actions with a status- and role-aware Actions menu for Edit, Preview, Publish, Unpublish, Archive, Restore, Duplicate, Export JSON, and administrator-only Delete.
- Added course search and status filtering, non-wrapping status badges, responsive table controls, actionable error messages, and dashboard-stat refresh after course lifecycle changes. Removed the redundant action cards below the course table.
- Added an administrator-only deletion preview with counts for modules, topics, assessments, resources, course and internship enrollments, progress, bookmarks, attempts, payments, and certificates.
- Permanent deletion is limited to unused draft or archived courses. Student enrollments/progress/bookmarks, assessment history, and linked internship programs or records block deletion with reasons and an Archive option.
- Deletion now requires the exact course title in the UI and API, locks the course curriculum in a transaction, and records the successful deletion and relationship counts in the existing audit log.
- Course duplication explicitly creates a draft. Unpublish and restore actions are audited; courses with publication history remain immutable and must be duplicated before editing. General course updates can no longer change publication status directly.

### Validation completed

- Focused admin CMS backend suite: **22 tests passed**, including administrator-only deletion, preview counts, exact-title confirmation, safe draft and archived deletion, protected learner/internship/payment/certificate records, audit logging, draft-only duplication, and unpublish/restore immutability.
- Django system check: passed.
- Migration consistency: no changes detected.
- Frontend lint: passed without warnings.
- Frontend production build: passed.
- No authenticated browser walkthrough was performed in this turn. Browser verification still requires an authorized admin session; backend lifecycle behavior was exercised using an isolated test database.
- No model or migration changes were introduced. Existing local and production course records were not used as deletion test fixtures.

## Admin CMS course update and refresh recovery (2026-12-16)

**Status: Implemented locally and covered by targeted regression tests. No existing course data was changed or deleted; no commit, push, deployment, or production change was made.**

- Reproduced PATCH using the course detail response as the edit form payload. It returned HTTP 400 with `{"thumbnail":["The submitted data was not a file. Check the encoding type on the form."]}` because the existing thumbnail URL was sent as an uploaded image.
- Course edits now submit only editable fields and include `thumbnail` only when a new browser `File` was selected. Otherwise the field is omitted, preserving the existing image. A replacement image continues through multipart upload.
- Verified that unchanged slugs are accepted for the current course, genuinely conflicting slugs are rejected, partial updates preserve unchanged fields, and backend validation errors stay associated with inputs inside the modal.
- Published courses remain immutable. The Courses view now explains that users must duplicate a published course, edit its draft copy, validate it, and publish the draft through the supported workflow.
- Found that the automatic access-token refresh path did not retry after CSRF returned 403, unlike the explicit refresh path. Both now share a single retry that obtains a fresh CSRF token and retries once; a missing/expired refresh session still fails closed.

### Validation completed

- Course CMS tests: **18 passed**, including the exact thumbnail-URL PATCH failure, updating a draft without replacing its image, replacing the image, all editable scalar fields, duplicate slug rejection, and the published-course safeguard.
- Frontend lint: passed without warnings.
- Frontend production build: passed.
- Django system checks passed during the targeted test run.
- Local browser network verification of the refresh recovery path observed: protected request **401**, stale-CSRF refresh **403**, fresh CSRF fetch **200**, then refresh **401** because this browser had no valid refresh session. The CSRF retry worked; authentication was not bypassed.
- Full authenticated browser CRUD was unavailable: the browser was logged out and the local database contains only published courses, with no draft course suitable for editing. No existing course was duplicated or changed to manufacture a browser fixture.

### Remaining limitations

- Browser verification of draft editing, thumbnail replacement, and public visibility after publication remains unperformed until an authorized admin session and an existing draft course are available. Backend regression tests exercise those API behaviors without retaining test records.

## Admin CMS course creation and validation fix (2026-12-16)

**Status: Implemented and verified locally. No commit, push, deployment, production database/content change, role change, or production environment change was made.**

- Confirmed the course creation failure was caused by the DRF `slug` field rejecting an empty value before serializer-level auto-generation ran. The original response for an empty slug was `{"slug":["This field is required."]}`.
- Made the course slug optional at serializer validation, generate it from the title when omitted or blank, preserve an existing slug on partial updates that omit it, and return a field-specific error when the resulting slug is empty or already used.
- Updated CMS form error handling to accept DRF's direct field-error response shape as well as `detail`-wrapped errors. Backend messages now appear below the matching input and in a readable form-level summary.
- Kept category selection API-backed and ID-valued, and retained safe JSON/multipart handling for optional thumbnail uploads.
- Kept authentication, refresh-cookie, CSRF, administrator permissions, course publication rules, and student records unchanged.

### Validation completed

- Course CMS regression tests: **17 passed**, including omitted/blank slug generation, duplicate slug validation, PATCH without a slug or thumbnail, optional thumbnail upload, publication validation, and successful publication.
- Full backend suite: **149 tests passed**.
- Django system check: passed.
- Migration consistency: no changes detected.
- Frontend lint: passed without warnings.
- Frontend production build: passed.
- Local browser verification at `/admin-dashboard/courses` confirmed:
  - Duplicate slug returned HTTP 400 with `{"slug":["course with this slug already exists."]}` and rendered the backend message under the Slug input plus a readable summary.
  - Empty-slug course creation without a thumbnail returned HTTP 201 and generated `browser-generated-slug-no-thumbnail`.
  - PATCH edit returned HTTP 200, changed the title, and retained the original generated slug.
  - Empty-slug course creation with a thumbnail returned HTTP 201; the database record held the uploaded thumbnail.
  - Backend publication tests reject incomplete courses and successfully publish a complete draft.
- Refresh behavior was checked separately in the browser. An intentionally stale/missing CSRF cookie produced one HTTP 403, followed by a fresh CSRF request (200) and a successful refresh retry (200). An expired access token also refreshed successfully before the protected request retried. No unrecovered authentication failure was reproduced; the initial deliberate 403 remains visible in DevTools.
- Removed the exact draft reproduction courses, debug category, unused debug account, and the newly generated browser test image. Disabled the `course-repro-admin` account rather than deleting it because retained audit rows reference it; left an older `logo.webp.png` media file untouched because its provenance is ambiguous.

### Remaining limitations

- Other CMS API regression tests passed as part of the full suite, but every distinct CMS form was not manually exercised in the browser during this course-specific fix.
- The intentionally stale-CSRF scenario recovers automatically but may still show its initial rejected 403 request in browser DevTools.

## Dedicated administrator, student and mentor authentication portals (2026-12-15)

**Status: Implemented locally. No commit, push, deployment, production database/content change, role change, or production environment change was made.**

- Added standalone `/admin-login` and `/mentor-login` routes with isolated premium layouts that do not render the public header, footer, welcome modal, or student registration controls.
- Added reusable [PortalLoginPage.jsx](/D:/Jodu/frontend/src/pages/PortalLoginPage.jsx) with username/password fields, show/hide password, loading/error states, secure recovery link, role-specific messaging, and explicit account-switch handling.
- Kept `/login` and `/register` as the student authentication routes.
- Added role-gated backend endpoints:
  - `/api/v1/auth/login/` accepts `STUDENT` only.
  - `/api/v1/auth/admin/login/` accepts `ADMIN` and `CONTENT_MANAGER`.
  - `/api/v1/auth/mentor/login/` accepts `MENTOR`.
- Added safe, generic unauthorized-portal errors and inactive-account rejection before JWT issuance.
- Preserved existing JWT access tokens, HttpOnly refresh cookies, CSRF-protected refresh, authentication throttling, and refresh-token rotation.
- Added role-safe intended-destination validation so administrators cannot be redirected into student/mentor routes and vice versa.
- Updated protected-route redirects:
  - Admin routes → `/admin-login`
  - Mentor routes → `/mentor-login`
  - Student routes → `/login`
- Added role-specific logout destinations:
  - Administrator/Content Manager → `/admin-login`
  - Mentor → `/mentor-login`
  - Student → public website
- Added explicit account-switch UI when a signed-in user attempts to enter a portal for a different role.
- Preserved public guest learning, the existing CMS, student progress, internship eligibility, payments, certificates, and mentor/admin permissions.

### Validation completed

- Portal authentication tests: **6 tests passed**.
- Full backend suite: **145 tests passed**.
- Django system check: passed.
- Migration consistency: no changes detected.
- Frontend lint: passed without warnings.
- Frontend production build: passed.
- `npm audit --audit-level=low`: **0 vulnerabilities**.
- Browser verification confirmed:
  - Admin login rejects a student account with a safe error.
  - Admin login accepts an ADMIN account and redirects to `/admin-dashboard`.
  - Content Manager authorization is accepted by the backend.
  - Mentor login accepts a MENTOR account and redirects to `/mentor/internships`.
  - Student login accepts a STUDENT account and redirects to `/dashboard`.
  - Student credentials are rejected by admin/mentor portals.
  - Admin and mentor sessions survive refresh.
  - Admin and mentor logout return to their respective portal.
  - Unauthenticated admin and mentor routes redirect to the correct portal.
  - Admin login has no public header/footer or welcome modal.
  - Mobile admin login has no horizontal overflow.
- Temporary portal test accounts were removed after browser verification.

### Remaining limitations

- The browser mentor dashboard showed a 403 after authentication because the temporary mentor account did not have a `MentorProfile`; authentication and session restoration were successful, and the existing authorization boundary behaved correctly.
- Real production user records and live SMTP recovery delivery were not used.
- A complete cross-browser account-switch test remains dependent on multiple real role accounts and a production-like session environment.

## Complete admin CMS features (2026-12-15)

**Status: Implemented locally. No commit, push, deployment, production database/content change, payment change, certificate change, or production environment change was made.**

- Added a dedicated visual MCQ editor for draft assessments with exactly four options, one required correct answer, marks, difficulty, code snippets, explanations, question reordering, deletion, and assessment duplication.
- Added administrator-only draft course preview at `/admin-preview/:courseId`, reusing the premium learning components for tutorials, code examples, interview Q&A, practice exercises, study materials, and assessment structure. Preview responses never expose correct-answer flags.
- Added transactional accessible Move Up/Move Down controls for modules, topics, content blocks, and MCQ questions. Published curriculum ordering is rejected by the backend.
- Added course-builder actions for Save Draft, Preview, Validate, and Publish, with unsaved-change confirmation and actionable backend validation errors.
- Added search controls to CMS tables and a responsive administrator course-builder workflow.
- Expanded JSON import to support complete tutorials, code examples, interview questions, exercises, external study materials, projects, assessments, and MCQ options.
- Added import preview with resource counts, duplicate/conflict reporting, validation errors, warnings, JSON and CSV template downloads, and a bounded 50 MB / 150-topic / 5,000-resource synchronous limit.
- Added image upload support for lesson blocks and study-material upload support.
- Preserved historical assessment attempts and snapshots by editing only draft curriculum; published curriculum remains immutable.
- Preserved administrator-only authorization, guest learning, JWT/CSRF behavior, student progress, payments, certificates, and internship eligibility.

### Validation completed

- CMS-focused tests: **13 tests passed**.
- Full backend suite: **143 tests passed**.
- Django system check: passed.
- Migration consistency: no changes detected.
- Frontend lint: passed without warnings.
- Frontend production build: passed.
- `npm audit --audit-level=low`: **0 vulnerabilities**.
- The rich-text dependency was reviewed without `npm audit fix --force`; `react-quill-new` was downgraded to 3.7.0 and the transitive Quill dependency was updated by non-breaking `npm audit fix`.
- Browser verification confirmed a representative complete JSON import preview and import, all supported resource counts, MCQ creation with four options, question reordering, assessment duplication, draft preview tabs, and mobile drawer/no-horizontal-overflow behavior at 375px.
- Temporary browser administrator, imported course, audit records, and fixture files were removed after verification.

### Remaining limitations

- CSV templates are downloadable but CSV upload is not yet a second import format; complete curriculum upload is JSON.
- Drag-and-drop ordering is not implemented; accessible Move Up/Move Down controls provide the supported ordering workflow.
- The 150-topic import is synchronous and bounded to 50 MB/5,000 resources. A background staged-import queue was not added because the current deployment does not provide a durable job queue.
- The course builder does not yet provide a separate rich-text visual preview or topic-level publication controls; course-level validation/publication remains the implemented workflow.
- Real production media-volume upload, large 150-topic load testing, and deployment remain outside this local task.

## Custom administrator CMS (2026-12-15)

**Status: Implemented locally for the core curriculum CMS and administration portal. No commit, push, deployment, production database/content change, payment change, certificate change, or production environment change was made.**

- Added server-authorized CMS endpoints under `/api/v1/admin/cms/` for categories, courses, modules, topics, lesson blocks, code examples, interview questions, practice exercises, study materials, assessments, MCQs, and mini projects.
- Added administrator-only student, enrollment, payment, mentor, certificate, internship, and audit-log APIs under `/api/v1/admin/`.
- Added `AdminAuditLog` with a migration and audit entries for create, update, delete, publish, archive, duplicate, import, and export actions.
- Added draft-safe course lifecycle handling: published courses and their curriculum are immutable, must be duplicated before editing, and can be archived without deleting dependent records.
- Added transactional JSON curriculum import, duplicate-slug protection, 10 MB limits, draft-only creation, validation rollback, and re-importable JSON export.
- Added server-side rich-text sanitization and integrated `react-quill-new` for authorized rich-text lesson editing.
- Added category/course CRUD, course duplication/archive/publication, course builder module/topic creation, integrated topic resource editing, and resource CRUD.
- Added responsive custom admin portal routes:
  - `/admin-dashboard`
  - `/admin-dashboard/categories`
  - `/admin-dashboard/courses`
  - `/admin-dashboard/builder`
  - `/admin-dashboard/content`
  - `/admin-dashboard/examples`
  - `/admin-dashboard/interviews`
  - `/admin-dashboard/exercises`
  - `/admin-dashboard/assessments`
  - `/admin-dashboard/materials`
  - `/admin-dashboard/projects`
  - `/admin-dashboard/import`
  - `/admin-dashboard/students`
  - `/admin-dashboard/internships`
  - `/admin-dashboard/enrollments`
  - `/admin-dashboard/mentors`
  - `/admin-dashboard/payments`
  - `/admin-dashboard/certificates`
  - `/admin-dashboard/audit`
- Preserved existing JWT authentication, refresh-cookie/CSRF behavior, role permissions, guest learning, student progress, assessment snapshots, internship eligibility, payment verification, and certificate rules.

### Validation completed

- `python manage.py test apps.courses.test_admin_cms` — **8 tests passed**.
- Full `python manage.py test` — **138 tests passed**.
- `python manage.py check` — passed.
- `python manage.py makemigrations --check --dry-run` — no changes detected.
- `npm.cmd run lint` — passed without warnings.
- `npm.cmd run build` — passed.
- Browser verification with a temporary local administrator confirmed category creation, course creation, module/topic creation, lesson-block creation, transactional JSON import, real dashboard statistics, and mobile drawer behavior at 375px.
- Browser verification confirmed the CMS returns no page-level horizontal overflow at mobile width.

### Remaining limitations

- The custom portal currently provides read-only operational views for internship programs, enrollments, mentors, payments, and certificates; it does not yet implement all administrative mutation workflows for those domains.
- Settings, CSV template downloads, background large-import jobs, drag-and-drop ordering, full draft-to-preview publication review UI, and a dedicated live student-view preview are not yet implemented.
- MCQ question/options APIs are implemented, but the portal currently exposes them through the generic assessment API rather than a dedicated visual question editor.
- Full 150-topic import performance has not been load-tested. The current bounded synchronous importer is limited to 10 MB and is suitable for controlled imports; a background queue is not available in the current deployment.
- The CMS migration was applied only to the local database. Production migration, backup, media storage, and deployment remain outside this task.

## Premium learning page redesign (2026-12-15)

**Status: Implemented locally; no commit, push, deployment, database/curriculum change, payment change, or certificate change was made.**

- Replaced the learning workspace with a premium responsive layout using the existing JoduSkills blue, navy, white, and golden-orange palette, with dedicated light/dark styling.
- Rebuilt the course sidebar with a blue gradient course card, trophy progress card, lesson search, compact animated module accordions, complete module/topic labels, and state-aware lesson icons.
- Added a reusable lesson hero with breadcrumbs, module context, responsive topic title wrapping, duration, API-derived introduction text, bookmark control, and a generic course illustration that does not assume a specific subject.
- Added accessible icon-based Tutorial, Code Examples, Interview Q&A, Practice, Study Materials, and Assessment tabs with keyboard navigation and sticky behavior.
- Added reusable database-driven lesson section cards for objectives, introduction, definition, syntax, real-world use, mistakes, best practices, notes, summaries, tables, lists, images, code, and output.
- Redesigned code examples with a navy editor, line numbers, language labels, copy feedback, explanation, and expected output.
- Replaced interview demo UI with API-backed searchable/filterable accordion cards, difficulty and importance indicators, and Expand All/Collapse All controls.
- Added polished practice challenge cards with requirements, sample input/output, hints, revealable solutions, explanations, and copyable code.
- Added a modern server-graded assessment flow with question navigation, selectable option cards, progress, result metrics, answer review, retry, guest disclaimers, and preserved answer-key secrecy before submission.
- Preserved guest bookmarks/practice persistence, enrolled-student sequential access, server-authoritative progress, JWT authentication, and internship eligibility behavior.

### Validation completed

- `npm.cmd run lint` — passed without warnings.
- `npm.cmd run build` — passed.
- Desktop browser verification at 1440px confirmed the premium hero/sidebar layout, all six tabs, code copy, interview expansion, practice solution reveal, guest assessment submission/review, dark mode, and no page-level horizontal overflow.
- Mobile browser verification at 375px confirmed the lesson hero, horizontal tab scrolling, accessible course drawer, and no page-level horizontal overflow.
- Guest assessment verification confirmed no answer key is shown before submission; submission is graded by Django and exposes review/explanation only after submission.
- Existing backend suite remains unchanged by this frontend-only redesign; the previously completed 130-test backend run remains the latest backend validation.

### Remaining limitations

- Authenticated-student browser verification was not repeated because no local test credentials were supplied; existing backend tests continue to cover official progress and assessment ownership.
- The redesigned page uses the existing API fields. Courses without a published introduction block use the available topic/course metadata and do not invent placeholder educational content.
- Live production visual verification and deployment remain outside this local-only task.

## Open learning platform upgrade (2026-12-15)

**Status: Implemented locally; no commit, push, production publication, deployment, or production data/feature-flag change was made.**

- Added a first-visit welcome modal for anonymous users with Login, Create Free Account, Continue Learning as Guest, and dismiss actions. The modal respects the existing public-registration flag and stores a single guest/dismissed preference in localStorage so it does not repeat on navigation, refresh, or later visits in the same browser. Authenticated users do not see it.
- Changed published course routes to public, endpoint-specific read access. Anonymous users can now open published course details, curricula, lesson tutorials, code examples and outputs, interview answers, practice exercises and solutions, study materials, and assessments without sequential restrictions. Unpublished courses, modules, topics, resources, and assessments remain inaccessible.
- Added `PublicLearningRateThrottle` at 120/minute and `GuestAssessmentRateThrottle` at 20/minute. Existing global authentication, JWT refresh-cookie, CSRF, and private endpoint permissions remain unchanged.
- Added opaque database-backed guest assessment attempts with short-lived server snapshots and random UUID tokens. Guest assessment start responses exclude correct answer IDs; submission is graded server-side and answer explanations/correct options are returned only after submission. Guest attempts never create official assessment attempts, topic progress, or internship eligibility evidence.
- Added guest localStorage persistence for bookmarks, recently viewed topics, and practice completions. The learning workspace labels this as guest practice and displays the persisted local result count; official enrolled-student progress remains server-authoritative.
- Updated course detail and catalog actions to use Start Learning for guests, made published lesson navigation public, and preserved sequential access for enrolled students.
- Preserved public internship listings, plan descriptions, and the INR 299/799 plans. Guest Apply/Enroll actions now use a validated `returnTo` URL that retains the selected internship and plan through Login or Registration.
- Added the additive `assessments.0002_guestassessmentattempt` migration and applied it only to the local development database. Existing production/local learner records were not reset or deleted.

### Validation completed

- `python manage.py test` — **130 tests passed** on the isolated Django test database.
- `python manage.py check` — passed with no issues.
- `python manage.py makemigrations --check --dry-run` — no changes detected.
- `npm.cmd run lint` — passed with no warnings.
- `npm.cmd run build` — passed.
- Local browser verification at desktop width confirmed the first-visit modal, guest selection, public lesson access, a persisted guest bookmark after refresh, server-side guest assessment grading, answer-key concealment before submission, a persisted practice-result count after refresh, modal non-repetition, and preserved internship plan selection/login return URLs.
- Local browser verification at 375px confirmed the responsive course catalog and guest learning workspace, including the mobile navigation/menu controls.
- Browser verification confirmed the one-month plan displays ₹299 and four weeks and the three-month plan displays ₹799 and twelve weeks.
- The local public API returned 200 for published course/topic resources and 401 for private student endpoints. Automated tests additionally verify unpublished topic denial, private attempt ownership, guest attempt replay denial, and unchanged Admin/Mentor permissions.

### Remaining limitations

- A complete authenticated learner browser journey and post-login internship return were not completed because no local test account credentials were supplied; backend tests continue to cover registered student assessment history, progress, role permissions, eligibility, enrollment, and private records.
- Public registration remains controlled by the existing feature flag; production registration and all payment/certificate flags remain disabled.
- Production database migration state, Railway media storage, live payment/webhook operation, real email delivery, and backup/restore readiness remain unverified.
- Guest progress is intentionally browser-local and is never accepted as official course completion or internship eligibility evidence.

## Current feature branch: Resend email integration

**Status: Implemented locally on `feature/resend-email-integration`, branched from the clean `main` checkout.** No production configuration or data was changed; no commit, push, or deployment was made.

- Added a Django email backend that sends through Resend's HTTPS API, supports text/HTML and attachments, uses environment-provided credentials and timeout, and logs only sanitized error status.
- Kept Django SMTP selectable. Production readiness now recognizes both backends, rejects test-only sender domains, and verifies Resend sender domains against the provider's domain list. Provider/API failures fail the readiness check without exposing credentials or response content.
- Added mocked tests for delivery payloads, sanitized provider errors, domain verification/readiness, and password-reset email delivery through the shared reset workflow.
- Added `RESEND_API_KEY` to environment examples and documented Railway setup, verified sender requirements, and SMTP fallback in [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md).
- Targeted validation: `python manage.py test apps.core.test_email_backends apps.accounts.tests.PasswordResetResendTests` — **7 tests passed** using the isolated Django test database; `git diff --check` passed.
- No migration or frontend change is required. Registration, live payments, paid enrollment, certificate issuance, and Razorpay test mode remain disabled.

### Certificate end-to-end verification (2026-12-10)

- Used a separate SQLite database with synthetic TEST SAMPLE accounts, a verified test-payment record, 31 elapsed days, course completion, four mentor-approved assignments, and an approved project.
- In the local browser, the assigned mentor submitted final completion approval; Django confirmed eligibility and issued a certificate with a unique JDS number. The student certificate endpoint returned a branded PDF; its QR payload matched the public verification URL and its PDF displayed `TEST / SAMPLE - NOT A VALID CREDENTIAL`.
- Public verification displayed valid status, then revoked status after revoking only the synthetic certificate. Targeted tests confirmed unauthorized and revoked downloads are denied and certificate bytes are non-empty.
- `apps.certificates.tests` plus `apps.internships.tests`: **25 tests passed** on isolated SQLite. Frontend lint and production build passed. Fixed the student completion panel incorrectly saying it was still awaiting mentor approval after completion.
- No production database/settings, real student dates, commit, or deployment were changed.

### Authentication recovery fix (2026-12-09)

- Auth route changes now remount the form with fresh state. Login, registration, forgot-password, and reset-password success/error messages are separated; forgot-password remains generic, and “Password updated” appears only after a successful reset response.
- Targeted `python manage.py test apps.accounts.tests` — **20 tests passed**, covering console-email reset-link generation, URL/token validity, expiry and single use, plus stale or invalid refresh cookies returning HTTP 401 and being cleared. Final full backend run — **123 tests passed** with Django system checks clean, using an isolated SQLite test database.
- Final browser verification used a synthetic student in a separate SQLite database and Django’s console email backend. The actual generated link opened the reset form; the unmocked confirmation returned HTTP 200, the old password was rejected (401), the new password logged in successfully (200), and reusing the token was rejected (400). “Return to sign in” displayed the login form. The reset URL was captured in memory and was not included in output.
- Frontend lint and production build passed. The back-link/heading gap measured 32px. No migration, production data/flag change, commit, or deployment was made; delivery through a real email provider remains unverified.

### Final local workflow verification (2026-12-09)

- `python manage.py test` — **119 tests passed** on the isolated local test database; Django system checks passed. Coverage exercises registration/login, course enrollment and assessments, internship enrollment/submissions/resubmission, mocked Razorpay payment verification, mentor evaluation/completion eligibility, PDF and QR certificate flows, and student/Admin dashboard APIs.
- These are automated backend tests with isolated test data and mocked provider responses. No live Razorpay or Resend request was made. No production database, account, curriculum, or feature flag was changed.
- Frontend `npm.cmd run lint` and `npm.cmd run build` both passed.
- Browser check on the local Vite app: `/terms`, `/login`, `/register`, `/internships`, and `/certificate-verification` rendered at 320, 375, 768, 1024, and 1440 CSS pixels without horizontal overflow. Official certificate verification correctly showed Coming Soon while issuance is disabled.
- The earlier broad workflow browser check used only the local Vite app, so course/internship journeys and student/Admin dashboard layouts were not verified in-browser. Subsequent authentication browser verification with isolated Django/SQLite is recorded above. The live Resend sender and Razorpay checkout remain unverified.
- No defect was confirmed during that earlier broad workflow check; the authentication defects reproduced and fixed afterward are recorded above.
- Next verification requires starting a local Django instance against an isolated test database and using provider mocks/test credentials for interactive checkout; custom domain purchase and production sender verification remain postponed. Keep all production feature flags disabled.

## Existing internship management, payments, certificates and account operations

**Status: Existing implementation present in the clean `main` baseline used by this feature branch.** The test results and production observations below are from earlier work and are retained as historical context; this Resend task did not modify those features or production.

### Account recovery, notifications and dashboards

- Added throttled forgot-password and reset-confirmation APIs using Django's one-time password-reset tokens, generic account-enumeration-safe responses, configured token expiry, password validation, and refresh-token blacklisting after a successful reset. The React recovery pages now request and consume reset links.
- Added SMTP configuration through environment variables. Payment confirmation, paid enrollment activation, internship completion, and certificate availability emails are scheduled after database commit; delivery errors are logged without logging recipient addresses or rolling back financial/completion state.
- Expanded the student dashboard with internship progress, payment attempts, dates, certificate eligibility/status, and latest mentor feedback. Added a mobile-responsive Admin overview with aggregate-only student, enrollment, payment, and certificate metrics, while detailed record management remains in permission-controlled Django Admin.
- Added `python manage.py check_production_readiness` to check production security flags, HTTPS origins, SMTP or Resend email configuration, database/migration state, persistent media-volume mounting/writability, and operator-recorded backup/restore evidence. It does not create database backups or perform restores; media verification briefly creates and deletes a temporary file.
- No migration was needed for this batch. The existing payment/webhook and certificate migrations on the feature branch remain unreviewed for production release.
- Final validation: `python manage.py test` — **112 tests passed**; `python manage.py check` — passed; `python manage.py makemigrations --check --dry-run` — no changes; `npm.cmd run lint` — passed without warnings; `npm.cmd run build` — passed. New tests cover reset-link privacy/replay protection, refresh-token invalidation, notification idempotency, Admin permission scoping, and readiness checks.
- SMTP delivery, production volume attachment, actual Railway backup/restore evidence, and visual/browser verification of the newly added dashboard pages were not exercised. No production settings/data were modified. No commit, push, merge, or deployment was made.
- Required production configuration is listed in [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md). Keep registration, live payments, paid enrollment, and certificate issuance disabled.

- Kept the existing Django-managed INR 299/799 plan prices and enrollment price snapshots authoritative. Added Razorpay test-order creation, checkout response data, server signature verification, provider-side captured/failed status checks, server-side amount/order/currency matching, cancellation handling, and deduplicated signed `payment.captured` / `payment.failed` webhooks. Test checkout requires `DEBUG`, `RAZORPAY_TEST_MODE`, `ENABLE_PAID_INTERNSHIP_ENROLLMENT`, all test credentials, and `ENABLE_LIVE_PAYMENTS=False`.
- Added React test checkout, payment-attempt history, verified activation refresh, and failure/cancel states. The frontend flag remains false in the production Docker build. Client-submitted prices and payment outcomes are never trusted.
- Added eligibility-gated certificate snapshots and branded PDF generation using the existing JoduSkills logo, brand colors, certificate number, period, issue date, signature placeholder, and QR verification URL. Issuance and student downloads are hard-gated to DEBUG plus `ENABLE_CERTIFICATE_ISSUANCE`; eligibility rechecks verified payment, elapsed duration, required approved assignments/projects, assigned-mentor evaluations, and the final assigned-mentor recommendation.
- Added minimal public valid/invalid/revoked verification, owner-only non-revoked PDF downloads, and Django Admin revocation. Public verification does not expose a student's name, email, or revocation reason.
- Added migrations: internship payment status/order indexing, webhook event records, and certificate records. Required production migration review and backup have not been performed.
- Added isolated provider-mocked regression tests for invalid payment/webhook signatures, mismatched amounts, captured/failed payments, duplicate/replayed webhooks, cancellation/retry, eligibility gates, PDF generation, privacy, unauthorized downloads, and revocation.
- The initial payment/certificate batch passed 103 tests; the consolidated account/operations batch subsequently passed the full 112-test suite. Both use Django's isolated test database; no production database, production curriculum, or learner data was changed.
- Browser check: the production-built verification route rendered a mocked valid-certificate response at 390px mobile width. Real Razorpay checkout, authenticated student checkout, Admin browser revocation, and live webhook delivery were not exercised; no provider credentials were used.
- Production flags remain `ENABLE_LIVE_PAYMENTS=False`, `ENABLE_PAID_INTERNSHIP_ENROLLMENT=False`, `ENABLE_CERTIFICATE_ISSUANCE=False`, and `RAZORPAY_TEST_MODE=False`. No commit, push, merge, or deployment was made.
- To test locally only, configure the test Razorpay credentials and flags described in [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md); never set those flags or test secrets on the production service.

## Current follow-up: Production readiness

**Status: The internship curriculum fix is deployed and verified.** A separate public-registration guard is local only and has not been committed, pushed, or deployed. The current status below supersedes archived Milestone 2E notes later in this file, which were written before the course was published.

### Production deployment record

- Added the Railway Docker deployment, production Django settings, Gunicorn startup, database-aware health check, same-origin React/Django routing, WhiteNoise static serving, private persistent-media configuration, and a release-only migration command. Production payment processing, paid internship enrollment, and certificate issuance default to disabled.
- Added [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md) with private GitHub setup, Railway/MySQL configuration, reviewed course-content transfer, migration and superuser steps, domain/HTTPS checks, backup/restore, rollback, and future-release guidance.
- The production Python course and internship program are published. The course has 3 modules, 9 topics, 99 lesson blocks, 27 examples, 135 interview questions, 27 exercises, 9 assessments, 90 MCQs, 360 options, and 3 mini projects. No local learner accounts, progress, attempts, or private media were transferred.
- `python manage.py test` — **84 tests passed** on the isolated local test database. `python manage.py check` passed. `python manage.py makemigrations --check --dry-run` found no model changes.
- `python manage.py check --deploy` exited successfully with 46 advisory warnings: 44 existing drf-spectacular schema warnings and two HSTS subdomain/preload advisories that require a confirmed domain policy. A separate production-settings migration check could not verify MySQL connectivity using its dummy hostname; the local-settings migration consistency check passed.
- `collectstatic` copied 191 files and post-processed 176. Django client checks returned 200 for the SPA, course route, logo, fonts, JavaScript, and CSS; media and an unknown API route returned 404.
- `npm.cmd run lint` and `npm.cmd run build` passed. A clean `npm ci` and frontend checks passed in an isolated copy. The final same-origin production build used `/api/v1`; scanning its output found no `localhost:8000` or `127.0.0.1:8000` API references. The initial workspace `npm ci` encountered a Windows file lock, so the existing dependency tree was repaired without stopping the running process.
- Commit `7b894b3` fixed the curriculum request being gated by disabled paid enrollment and a plan-switch request race. A clean production browser load renders four weeks, switches to twelve weeks, and keeps enrollment Coming Soon. Homepage, health, course catalog, and internship APIs returned HTTP 200; anonymous requests to student enrollment, dashboard, topic content, interview, exercise, and assessment endpoints returned HTTP 401.
- Production home, course catalog/detail, internship, and registration pages were checked at 320, 375, 768, 1024, and 1440 CSS pixels with no horizontal overflow. Privacy and terms pages render and disclose that launch/legal details remain unresolved. The production Admin login page is available, but Admin CRUD was not tested.
- A production browser check found the registration form exposed despite unresolved legal/privacy details. A local default-off registration guard now closes both UI and API paths in production while keeping DEBUG/test registration available. The API regression test verifies HTTP 503 and no account creation; a local browser check confirms the Coming Soon notice and no account-creation button. This guard has not been deployed; avoid creating test accounts in production.
- Local smoke checks verified student login, refresh-cookie session restoration, profile retrieval, logout, and refresh-token invalidation. A synthetic administrator also authenticated into `/admin/`; both smoke-test accounts were created only in local transactions and rolled back. No production authentication writes were attempted.
- The production frontend build passed with `VITE_ENABLE_PUBLIC_REGISTRATION=false`. Dockerfile wiring was reviewed, but a full image build was not run because Docker CLI is unavailable in this workspace.
- Production remains deployed from `main` at `7b894b3`; local work is on `feature/complete-internship-management`. The earlier first-commit secret-scan notes describe that release only; review current changes before any future commit or push.
- The site is live on Railway. Public registration must wait for the missing business identity, address, applicable privacy rules, retention/deletion process, hosting/data-location details, age policy, and legal review listed in the deployment guide.
- Railway's pre-deploy migration command and production MySQL settings are configured, and the health endpoint is healthy; the applied production migration state, actual media-volume attachment, backup schedule, and restore readiness were not inspected in Railway. No production writes or database changes were made.

### Current verification and remaining steps

- Review the local public-registration guard before committing or pushing. It has not been deployed.
- The full authenticated learner journey was not run against production. The backend suite covers registration/login, enrollment, assessment pass/fail and sequential unlocking, bookmarks, and student scoping, but staging browser verification is still needed for session restoration, tutorials, protected downloads, and end-to-end progress.
- Verify Django Admin CRUD, production migrations, the Railway media volume, and database/media backup restoration in a secured staging environment. Do not write test records to production.
- Keep live payments, paid internship enrollment, and official certificate issuance disabled.

## Previously completed product work

### Splash screen enhancement

- Refined the six-second splash into a restrained luxury-tech treatment: midnight background, soft blue-violet ambient light, thin metallic rings, glass-like logo/title sweeps, six subdued converging particles, silver typography, and a delicate underline. It retains the logo, sequential title, and exact tagline without extra scenes or dependencies.
- The normal intro lasts 6 seconds: logo entrance from 0–1.5s, letter animation from 1.5–3.5s, tagline/underline reveal from 3.5–4.8s, final brand pulse from 4.8–5.5s, and 500ms fade from 5.5–6s. It still waits for authentication restoration and the initial route module; if startup takes longer, the complete brand remains until the app is ready. Internal React Router navigation does not replay it.
- Reduced-motion preference displays the complete logo, title, and tagline without animation and skips the intro wait.
- Browser verification sampled all five stages, confirmed each title letter appears in order, the tagline and underline reveal left-to-right, and splash removal at approximately 6 seconds. At 320px and 1440px, all brand content stayed within the viewport. Reduced-motion emulation showed all branding without animation.
- `npm.cmd run lint` — passed without warnings. `npm.cmd run build` — passed.

### Completed implementation: milestone 2F

- Added the internship data model and migration for `InternshipPlan`, `InternshipProgram`, `InternshipModule`, `InternshipEnrollment`, `InternshipAssignment`, `AssignmentSubmission`, `InternshipProject`, `ProjectSubmission`, `MentorProfile`, `MentorEvaluation`, and `InternshipCompletion`.
- Implemented backend validation and services for eligibility, enrollment price/duration snapshots, payment-pending state, verified activation, assignment/project submissions, evaluation history, assigned-mentor scope, server-calculated progress, required duration, and completion eligibility.
- Added Django Admin management with financial state, official marks, and completion records protected from unauthorized edits.
- Added idempotent Python internship seed content with separate four-week and twelve-week curricula, weekly assignments, practical projects, and publication validation. The Python internship program is published. Initial database-backed plans are One Month (30 days, INR 299) and Three Months (90 days, INR 799); Django Admin remains authoritative for later price/content edits.
- Connected the frontend listing/details, plan selection, payment-pending path, student internship dashboard, weekly curriculum, assignment/project submission and history, feedback/progress, and mentor dashboard/evaluation paths to Django APIs.
- Live payment collection/webhooks and official certificate issuance were not enabled.

### API surface

All routes are under `/api/v1/`:

- `GET /internships/programs/` and `GET /internships/programs/<program_slug>/`
- `GET /internships/eligibility/`, `POST /internships/enrollments/`
- `GET /internships/me/enrollments/`, `GET /internships/me/enrollments/<id>/`
- `POST /internships/me/enrollments/<id>/assignments/<assignment_id>/submissions/`
- `POST /internships/me/enrollments/<id>/projects/<project_id>/submissions/`
- `GET /internships/submissions/<submission_kind>/<submission_id>/download/`
- `GET /internships/mentor/dashboard/`
- `POST /internships/mentor/<submission_kind>/<submission_id>/evaluate/`
- `POST /internships/mentor/enrollments/<id>/completion/`

### Course preview and browser verification

- Fixed authenticated non-enrolled course detail: published outline and project summary previews are visible, while lessons, topic resources, and project instructions remain gated. Added regression tests for preview shape and protected detail.
- On the published Python course, an isolated QA student registered/logged in, enrolled, opened lesson content and interview questions, passed the first topic's assessment (10/10), and saw the next topic unlock. The bookmark remained after a full refresh, as did server progress (1/9 topics; 11.11%). No credentials or student details are recorded.
- Internship listing, plan prices, curricula, and distinct duration-specific projects were confirmed in the browser in the prior verification pass.
- Responsive checks at 320/375/768/1024/1440px were attempted on course detail and learning pages. An authenticated-header overflow at 320/375px was traced to the duplicate desktop username label and fixed at the existing mobile breakpoint; the username remains in the student menu. Repeated browser navigations then hit configured 429 throttling and redirected the authenticated verification page, so the complete post-fix responsive matrix remains pending. Rate limits were not changed.

### Verification actually run

- `python manage.py test` — **82 tests passed** (latest deployment-preparation run).
- `python manage.py check` — passed.
- `python manage.py makemigrations --check --dry-run` — passed; no model changes detected.
- Targeted course/project regression suite — **22 tests passed**.
- `npm.cmd run lint` — passed with no warnings.
- `npm.cmd run build` — passed.
- Browser verified the published Python course enrollment, lesson/interview access, assessment scoring, sequential unlocking, bookmarks, and progress persistence as summarized above.

### Remaining limitations

- No live payment gateway/webhook is enabled. Enrollment remains payment-pending until a trusted verified-payment activation is supplied; do not activate unpaid students.
- Official certificates are not issued. Eligibility checks are preparatory only and must not be presented as a certificate.
- Finish browser verification of mentor submission/evaluation, Django Admin authoring, and the responsive matrix after the configured throttle window clears. Do not reduce throttling to complete QA.

### Startup commands

Backend, from `backend`:

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

Frontend, from `frontend`:

```powershell
npm run dev -- --host 127.0.0.1
```

Local origins remain Django `http://127.0.0.1:8000` and Vite `http://127.0.0.1:5173`.

---

## Archived Milestone 2E.2 notes (pre-publication; superseded by current status)

## Implemented milestones

- **Milestone 1:** Responsive React learning UI, course navigation, tutorial resources, assessments UI, and interview-question UI.
- **Milestones 2A/2A.1:** Assessment and interview interfaces, demo progression, and original sequential-learning UI.
- **Milestone 2B:** Django project, custom user model, course hierarchy, Admin, MySQL configuration, health endpoint, and initial seed command.
- **Milestone 2C:** Dynamic learning-resource, assessment, enrollment, progress, bookmark, and project models; Admin registrations; import and seed commands.
- **Milestone 2D:** Registration/login, JWT refresh/logout, protected APIs, server-side assessment results, topic access, persistent progress, and publication validation.
- **Milestone 2E:** React integration for authentication, course discovery/details, enrollment, curriculum, topic resources, assessments, bookmarks, downloads, and dashboard.

## Milestone 2E.2 - Python curriculum audit and revision

- Captured the read-only, pre-change content audit in `backend/documentation/CONTENT_QUALITY_REPORT.md`. All 81 original blocks, 9 examples, 135 interviews, 27 exercises, 9 assessments, 90 questions, 360 options, and 3 mini projects matched the exact legacy seed baseline. No learner records or downloadable study materials existed.
- Added `revise_python_curriculum` with mutually exclusive `--validate-only`, `--preview`, and `--apply` modes. It checks full legacy fields, applies changes transactionally only to unchanged draft records, preserves existing IDs, skips conflicting/admin-edited records and assessments with attempts, creates no hierarchy rows, and never changes publication state. The original seed command was not repurposed.
- Applied the previewed revision in the local database: **732 existing-record updates, 36 additive lesson/example records, 0 conflicts**. Counts are now 11 protected lesson blocks, 3 examples, 15 distinct interview questions, 3 exercises, 1 required assessment with 10 MCQs/40 options per topic, and 3 revised mini projects. Existing database IDs were retained. No downloadable materials were added; topic revision notes are in the protected lesson content.
- MCQ correct answers are distributed across all four option positions per topic. Both question and option shuffling are enabled; correctness remains tied to option IDs in the attempt snapshot.
- Executed all 27 authored examples and 27 exercise solutions from the trusted source manifest in controlled local subprocess tests. Their stdout matched the authored expected output. No database-provided code was executed.
- Publication validation now separates draft content readiness from published-hierarchy visibility. The read-only dry-run validates selected Python content irrespective of its publication flags; final publication validation remains strict about course/module/topic/resource visibility. The live dry-run now passes while the course and selected resources remain unpublished. `--publish` is still an explicit, transactional action and was not run.
- Regression tests verify conflict preservation, repeated-apply idempotency, retained IDs, attempt/snapshot preservation, answer-key exclusion from shuffled attempt payloads, and rejection of uniform correct-option positions.
- Throttling investigation found the configured `auth: 10/minute` rate was unused. Authentication endpoints now apply that scoped throttle in addition to the unchanged `anon: 30/minute` and `user: 120/minute` limits. An endpoint test confirms the 11th auth-scoped request is throttled. The earlier browser 429 was observed during repeated page navigation; the exact throttling bucket was not captured.

## Stabilization changes completed

- Publication readiness is checked independently of publication flags. The `--publish` workflow validates the intended set first, publishes it inside a transaction, and runs strict published-hierarchy validation before commit; invalid content or final validation errors roll back the complete operation.
- Refresh credentials are issued only in HttpOnly cookies. Refresh is CSRF-protected; the frontend gets a CSRF token from Django and keeps access tokens in memory.
- Assessment submission now wraps row locking and evaluation in a transaction.
- The production learning JavaScript bundle contains no `is_correct`, `correct_option_id`, or `answer_key` fields; `correct_answers` is present only as the post-submission result count.
- Learning navigation prevents stale topic content from remaining visible, handles invalid topic IDs, and renders structured blocks without injecting HTML.
- Study-material downloads use authenticated API requests; course details request curriculum and projects dynamically.
- Fixed a course-detail lookup-parameter mismatch that caused HTTP 500 responses; published slugs now resolve and unpublished slugs return 404, with regression tests for both.
- Prevented authenticated mobile-header overflow by moving the logout action into the existing mobile navigation menu at widths up to 1110px.
- Added regression coverage for locked topic resources, unpublished resources, student-owned progress/bookmarks, and cross-student bookmark deletion.

## Historical course publication and content review (pre-publication)

- The live `python-programming` course remains **DRAFT**. The revision is applied, but no publication command with `--publish` was run.
- The live read-only publication dry-run passes with the selected set: **3 modules, 9 topics, 99 lesson blocks, 27 code examples, 135 interview questions, 27 exercises, 9 required assessments, 90 MCQs, 360 options, and 3 mini projects**. No downloadable study materials exist, and their absence does not block readiness.
- Regression tests verify read-only dry-run behavior, invalid-content rejection, atomic publication rollback, public course API visibility after publication, locked-topic authorization, and preservation of unrelated draft resources. No live `--publish` command was run; the course remains **DRAFT**.
- The baseline report documents the previous generic interviews/exercises/MCQs and first-option answer pattern. All content was revised; post-revision counts and answer-position distribution are recorded in `CONTENT_QUALITY_REPORT.md`.
- The baseline had no enrollments, progress, bookmarks, attempts, or study materials. The revision command did not alter learner records; tests cover preserving attempts and snapshots if they exist.
- No placeholder course was published and no administrator-edited records were overwritten.

## Verification actually run

### Backend

- `python manage.py check` - passed.
- `python manage.py makemigrations --check --dry-run` - passed; no model changes detected.
- `python manage.py test` - passed: **64 tests**, using Django's dedicated test database.
- Focused assessment and learning tests - passed: **19 tests**.
- Tests cover server-calculated results, incomplete/invalid/duplicate answers, limits/expiry, snapshot history, required assessments, attempt ownership, locked resource endpoints, unpublished resources, student data ownership, transactional curriculum revision, expected example outputs, content quality, and authentication throttling.
- The publication workflow tests additionally cover draft readiness, dry-run immutability, atomic rollback, public listing, sequential topic locking, and intentionally excluded draft resources.

### Frontend

- `npm.cmd run lint` - passed with no warnings.
- `npm.cmd run build` - passed.

### Local services and browser

- Django health endpoint at `http://127.0.0.1:8000/api/v1/health/` returned 200; Vite at `http://127.0.0.1:5173/courses` returned 200.
- The live course catalog API returns 200 with no published courses. Python course detail, curriculum, and projects endpoints now return 404 for the draft course.
- Vite and the API use `127.0.0.1` consistently. CORS preflight allowed the configured frontend origin with credentials and did not allow an untrusted origin.
- Browser verification created two isolated, non-privileged local QA students. Registration/login, duplicate-registration and invalid-login handling, authenticated dashboard session restoration after refresh, and non-exposure of refresh credentials to JavaScript were checked. No credentials, tokens, or cookie values are recorded here.
- The full published-course journey could not be run because the course remains unpublished. Enrollment, assessment retries/pass, persistent progress/bookmarks/history, and cross-module progression remain pending in browser.
- Direct-access and ownership checks are covered by automated backend tests; the complete browser/API authorization matrix is still pending.
- Browser responsive checks at 320, 375, 768, 1024, and 1440px found no horizontal overflow on the homepage, course catalog, registration, login, and authenticated dashboard. The mobile logout remains available in the opened navigation menu. The Python course detail route returns the expected 404 because it is unpublished; actual course-detail, learning, interview, assessment, and assessment-result layouts remain pending until valid course content is published.
- Repeated full-page browser navigation reached configured request throttling (429); protected-route checks after throttling are not counted as successful session tests.
- Admin-to-frontend content creation/edit/unpublish workflow and backend/network-failure UI scenarios remain unverified.

## Archived next actions (superseded by current status above)

1. Complete the human editorial review of the revised Python content. The readiness check passes, but the course must remain unpublished until that review and the authorized manual publication command.
2. After the owner manually publishes the course, compare database content with the API/browser and complete the learner journey, remaining browser access-control checks, Admin-to-frontend workflow, and course-detail/learning/assessment responsive checks using isolated test records.
3. Investigate the prior repeated-navigation 429 with request-level browser evidence; do not disable or loosen throttling to make verification pass.
4. Record actual browser results before marking Milestones 2E.1/2E.2 complete.

Do not begin internship development, payment integration, or certificate generation as part of this milestone.

## Nested Course Studio redesign (2026-12-16)

**Status: Implemented locally; browser-checked on isolated QA data. No production data was changed; no commit, push, or deployment was made.**

- Replaced the visible legacy curriculum navigation with route-driven Course Studio screens: `/admin-dashboard/courses`, `/admin-dashboard/courses/:courseId`, `/admin-dashboard/courses/:courseId/modules/:moduleId`, and `/admin-dashboard/courses/:courseId/modules/:moduleId/topics/:topicId`.
- Added course cards, module and topic folder-style listings, parent breadcrumbs, route-scoped records, integrated topic resource sections, import/export controls, previews, validation, and publication controls. Legacy curriculum paths redirect to Courses.
- Added transactional bulk module and topic creation, nested JSON import/export, parent ownership checks, draft-only imports, and draft module/topic slug generation with duplicate validation.
- Fixed repeated Categories list requests caused by an unstable default query object, and constrained the Studio layout after browser checks found mobile horizontal overflow.
- Course publish/unpublish state now refreshes immediately in the current Studio view and reports the result without requiring navigation.

### Validation completed

- Full backend suite: **176 tests passed** using the isolated MySQL test database before the final narrow UI/slug assertion changes.
- The latest published-course revision regression, including generated and duplicate module/topic slug assertions: **1 test passed**.
- Django system checks passed; migration check reported **no changes detected**.
- Frontend lint passed; production build passed after the final JSX/CSS changes.
- Authenticated browser checks used a temporary administrator and QA-only data in an isolated SQLite database. Course, module, and topic creation/editing and persistence after refresh were checked. The sidebar no longer shows the old Course Builder or separate resource-management links.
- Direct nested course/module/topic routes and the integrated editor were opened. Screenshots of all four Studio screens were captured.
- The same QA course was unpublished and republished in-browser. Each status changed immediately, and unpublishing retained its course identity and learner history. The public catalog did not list it while in draft.
- Anonymous public course/outline access was checked for published QA content. The QA topic intentionally had no lesson blocks, so its lesson page correctly displayed that lesson content was not published.
- Desktop, tablet, and mobile layouts were checked at 1440px, 768px, and 375px; no horizontal overflow was observed.

### Remaining Course Studio limitations

- Browser verification was not exhaustive for deletion/protected-record flows, reorder controls, bulk module/topic creation, JSON upload/paste, full-screen student preview, or CRUD across every resource type.
- The QA lesson contained no authored content; rendering of populated lesson blocks was not demonstrated in this browser pass.
- The focused backend test and frontend checks cover the final narrow changes; the full backend suite was not rerun after them. No production database, deployment, or real learner records were used.

## Protected curriculum deletion feedback (2026-12-16)

- Confirmed that a previously published module remains protected after unpublishing because its publication audit history and learner records must be retained. The API previously returned wording that could imply unpublishing would make permanent deletion possible.
- The API now distinguishes a currently published item from one already unpublished and explains that historical records cannot be permanently deleted. The frontend unwraps nested `detail` errors so users see the actual message rather than a `detail:` field label.
- Course Studio now marks previously published modules/topics as history-protected and disables their in-place edit/delete controls before the user submits a request.
- Regression test for historical deletion protection passes. Django checks, migration consistency, frontend lint, and production build pass.
- The specific Python Basics module has learner progress, a bookmark, assessment attempts, and published resources. It must remain stored; it is currently a draft and hidden from learners. A module/topic soft-archive action is not implemented yet.

## Resumed verification (2026-12-17)

**Status: Continued from the latest protected-curriculum-deletion milestone and reran the local validation baseline. No code implementation or existing data migration was added.**

- Full Django suite: **180 tests passed** using the isolated test database.
- Django system check: passed with no issues.
- Frontend lint: passed with no warnings.
- Frontend production build: passed.
- `git diff --check`: passed.
- Existing work remains uncommitted on `feature/v2-open-learning`; no commit, push, deployment, production database change, or production feature-flag change was made.
