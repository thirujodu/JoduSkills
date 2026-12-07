"""Authored V1.1 curriculum-expansion data for the existing Python course.

This module aggregates one authored module file per module from
`apps/courses/curriculum_modules/`, each exporting a single `MODULE` dict, into
the `NEW_MODULES` list consumed by `expand_python_curriculum`. Keeping each
module's content in its own file keeps individual files manageable as more
modules are authored; see
`backend/documentation/PYTHON_CURRICULUM_V1_1_PROGRESS_MANIFEST.md` for the
authoritative, resumable status of every module and topic in the full
35-module / 150-topic blueprint
(`backend/documentation/PYTHON_CURRICULUM_V1_1_BLUEPRINT.md`).

Every topic uses the schema validated by `apps.courses.curriculum_expansion`
(introduction/definition/objectives/syntax/real_world/common_mistake/
best_practices/note/summary/examples/interviews/exercises/mcqs). Every
authored example and exercise solution was executed in an isolated subprocess
and its output verified to match the stored `expected_output` exactly before
being added to its module file.

Currently authored (18 topics across 4 modules, out of the 150-topic target):
  - `python-modules-and-packages` (#12): 5 topics
  - `exception-handling` (#13): 5 topics
  - `file-handling` (#14): 5 topics
  - `python-scope-and-namespaces` (#27): 3 topics
"""

from apps.courses.curriculum_modules.modules_and_packages import MODULE as MODULES_AND_PACKAGES
from apps.courses.curriculum_modules.exception_handling import MODULE as EXCEPTION_HANDLING
from apps.courses.curriculum_modules.file_handling import MODULE as FILE_HANDLING
from apps.courses.curriculum_modules.scope_and_namespaces import MODULE as SCOPE_AND_NAMESPACES

NEW_MODULES = [
    EXCEPTION_HANDLING,
    FILE_HANDLING,
    MODULES_AND_PACKAGES,
    SCOPE_AND_NAMESPACES,
]
