# JoduSkills API Reference

Base URL: `/api/v1/`  
OpenAPI schema: `/api/schema/`  
Swagger UI: `/api/docs/` (development)

## Authentication

Access tokens are returned by registration, login, and refresh. The frontend keeps the access token in memory and sends it as `Authorization: Bearer <access>`. Refresh tokens are never returned in JSON; Django sets and rotates the `joduskills_refresh` HttpOnly cookie.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/v1/auth/register/` | Create a student account |
| `POST` | `/api/v1/auth/login/` | Username/password login |
| `GET` | `/api/v1/auth/csrf/` | Obtain a CSRF token for cookie-authenticated requests |
| `POST` | `/api/v1/auth/refresh/` | Rotate refresh cookie and return a new access token |
| `POST` | `/api/v1/auth/logout/` | Invalidate refresh token and clear cookie |
| `GET` | `/api/v1/auth/me/` | Current authenticated user |
| `GET`, `PATCH` | `/api/v1/auth/profile/` | Read/update current student profile |
| `POST` | `/api/v1/auth/change-password/` | Change current user's password |

Send cookies with `credentials: include`. Refresh and logout require the CSRF token in `X-CSRFToken`. An anonymous refresh with no refresh cookie returns `204`; invalid/expired refresh credentials are rejected. Registration always creates a student, not a staff or administrator.

## Public course APIs

- `GET /api/v1/categories/`
- `GET /api/v1/courses/`
- `GET /api/v1/courses/{course_slug}/`
- `GET /api/v1/courses/{course_slug}/curriculum/`
- `GET /api/v1/courses/{course_slug}/projects/`
- `GET /api/v1/courses/{course_slug}/interview-questions/` (authenticated, enrolled learner)

Course list supports `search`, `category`, `difficulty`, pagination, and stable ordering. Only publicly visible courses and published resources are returned. Authenticated curriculum responses include topic access/completion state and require enrollment.

## Protected topic APIs

- `GET /api/v1/topics/{topic_id}/`
- `GET /api/v1/topics/{topic_id}/content/`
- `GET /api/v1/topics/{topic_id}/examples/`
- `GET /api/v1/topics/{topic_id}/interview-questions/`
- `GET /api/v1/topics/{topic_id}/exercises/`
- `GET /api/v1/topics/{topic_id}/materials/`
- `GET /api/v1/topics/{topic_id}/assessments/`
- `POST /api/v1/topics/{topic_id}/start/`
- `GET /api/v1/materials/{material_id}/download/`

These endpoints require authentication, an active enrollment, published course/module/topic/resources, and sequential topic access. Downloads are authenticated and returned as attachments.

Locked resources return HTTP 403, for example:

```json
{
  "code": "TOPIC_LOCKED",
  "message": "Complete the prerequisite topic and pass its required assessments.",
  "prerequisite_topic": {
    "id": 4,
    "title": "Variables and Values"
  }
}
```

Unpublished or missing resources are not returned; resource and download lookups return 404 where applicable.

## Enrollment and progress

- `POST /api/v1/enrollments/` with `{"course_slug":"python-programming"}`
- `GET /api/v1/me/enrollments/`
- `GET /api/v1/me/courses/{course_slug}/progress/`
- `GET /api/v1/me/topic-progress/`
- `GET /api/v1/me/continue-learning/`

All learner-specific records are scoped to the current authenticated student.

## Assessment APIs

- `POST /api/v1/assessments/{assessment_id}/start/`
- `GET /api/v1/assessment-attempts/{attempt_id}/`
- `POST /api/v1/assessment-attempts/{attempt_id}/submit/`
- `GET /api/v1/assessment-attempts/{attempt_id}/result/`
- `GET /api/v1/me/assessment-attempts/`

Submission body:

```json
{
  "answers": [
    {
      "question_id": "101",
      "selected_option_id": "405"
    }
  ]
}
```

Django validates ownership, attempt/time limits, answer completeness, question and option identifiers, and duplicate answers. It calculates marks and pass status; client-supplied marks or completion flags are ignored. Correct-option keys are not returned before submission. Attempt history uses the snapshot taken when the attempt starts.

## Bookmarks and dashboard

- `GET /api/v1/me/bookmarks/`
- `POST /api/v1/me/bookmarks/` with `{"topic_id":1}`
- `DELETE /api/v1/me/bookmarks/{bookmark_id}/`
- `GET /api/v1/me/dashboard/`

Bookmark deletion is scoped to the owner; another student's bookmark is not addressable by the current student.

## Publication validation

Dry-run:

```powershell
python manage.py validate_publication python-programming
```

For a draft course, this is a read-only content-readiness check: it validates the intended resources irrespective of their current publication flags and does not update database records. For `python-programming`, it requires the reviewed nine-topic structure, substantive lesson blocks, three explained examples with expected outputs, fifteen distinct interview questions, three solved exercises, ten assessment questions with four options and correct answers distributed across all four positions, and the three specified mini projects. Optional study materials are not required. Extra draft resources outside the reviewed Python set remain unpublished.

For an already published course, the same command validates the published hierarchy separately, including public visibility of the selected course, modules, topics, and approved resources. Public APIs continue to filter on publication state, and learner-specific sequential topic authorization is unchanged.

The separate local-development content revision command supports read-only baseline validation, preview, and explicit transactional apply:

```powershell
python manage.py revise_python_curriculum --validate-only
python manage.py revise_python_curriculum --preview
python manage.py revise_python_curriculum --apply
```

It updates only records matching the original seed baseline, skips conflicts, preserves IDs and assessment attempts/snapshots, and leaves publication flags unchanged. The current Python course has been revised but remains unpublished.

After successful readiness validation and human content review, explicitly publish with:

```powershell
python manage.py validate_publication python-programming --publish
```

`--publish` validates the complete selected set before making changes, updates approved publication flags and course status within a database transaction, then performs published-hierarchy validation before commit. Any validation failure rolls all changes back. The current Python readiness check passes, but Python Programming remains a draft pending final human editorial review and full learner/browser verification; no publish command has been run.
