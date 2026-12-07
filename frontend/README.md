# JoduSkills frontend

Responsive JoduSkills web application built with React, Vite, JavaScript, React Router, and Lucide React. Preserve the existing logo, wordmark, blue/orange branding, Inter and JetBrains Mono fonts, and responsive UI.

## Requirements and local development

- Node.js 20.19+ or 22.12+
- npm
- Django API running at `http://127.0.0.1:8000`

From `frontend`:

```powershell
npm install
npm run dev
npm run lint
npm run build
```

The Vite development server uses `http://127.0.0.1:5173`. Configure the API in `.env` if needed:

```text
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

## Implemented frontend

- Responsive homepage, navigation, global search, footer, and theme toggle.
- Django-backed course catalog/details, course curriculum, enrollment, and mini-project listing.
- Registration, login, current-user information, session restoration, and protected routes.
- Learning route loads topic content, code examples, interviews, exercises, study materials, assessments, and progress from Django.
- Server-submitted assessments, persistent bookmarks, dashboard, authenticated study-material downloads, and API error states.
- Self-hosted Inter and JetBrains Mono fonts; lazy-loaded routes and code examples.
- Payment remains disabled. Unrelated later-milestone pages remain placeholders.

## Authentication and API behavior

- Access tokens are held in JavaScript module memory only.
- Django stores the rotating refresh token in an HttpOnly cookie. The frontend does not persist tokens in localStorage/sessionStorage.
- Refresh requests obtain a Django CSRF token and send it in `X-CSRFToken`.
- Use the same `127.0.0.1` hostname for frontend and API during local development so cookie behavior is consistent.
- API failures are surfaced to the page; production learning routes do not fall back to mock lesson or assessment content.

## Course publication status

Python Programming remains unpublished because its seeded interview and MCQ content is generic and needs editorial correction. The backend publication validator now rejects the unpublished hierarchy/content. Do not publish until educational review and validation pass. See the repository's `DEVELOPMENT_STATUS.md` for verified results and remaining browser work.

The earlier demo curriculum and client-side assessments are not authoritative and must not be used as production learning content or security controls.

## Validation status

- `npm.cmd run lint` passed without warnings.
- `npm.cmd run build` passed.
- Registration/login and dashboard session restoration were exercised in a local browser with isolated QA accounts.
- Homepage, catalog, registration, login, and dashboard were checked at 320, 375, 768, 1024, and 1440px with no horizontal overflow. Course-detail, learning, and assessment responsive checks and the complete published-course journey remain pending because no course is published.
