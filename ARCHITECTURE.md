# SmartMeal AI — Project Architecture

## Folder Structure

```
smartmeal-ai/
│
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── .env.example
│   │
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py        # SQLAlchemy engine, session, Base
│   │   └── init_db.py           # table creation / seed script
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py               # User model (role enum)
│   │   ├── restaurant.py         # Restaurant model
│   │   ├── menu_item.py          # MenuItem model
│   │   ├── schedule.py           # Schedule model
│   │   └── order_history.py      # OrderHistory model
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── user.py                # Pydantic: UserCreate, UserOut, Token
│   │   ├── restaurant.py
│   │   ├── menu_item.py
│   │   ├── schedule.py
│   │   ├── order_history.py
│   │   └── ai.py                  # AI request/response schemas
│   │
│   ├── auth/
│   │   ├── __init__.py
│   │   ├── jwt_handler.py          # token create/verify
│   │   ├── hashing.py               # password hash/verify
│   │   ├── dependencies.py          # get_current_user, role guards
│   │   └── router.py                # /auth/register, /auth/login
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── users.py                 # /users (profile)
│   │   ├── restaurants.py           # /restaurants CRUD
│   │   ├── menu_items.py            # /menu-items CRUD
│   │   ├── schedules.py             # /schedules CRUD + repeat-last-week
│   │   ├── order_history.py         # /order-history
│   │   ├── budget.py                 # /budget (weekly + projected spend)
│   │   └── ai.py                     # /ai/recommendations, /ai/budget-tips
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── user_service.py
│   │   ├── restaurant_service.py
│   │   ├── menu_service.py
│   │   ├── schedule_service.py
│   │   ├── budget_service.py
│   │   └── ai_service.py             # orchestrates LangChain agents
│   │
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── llm_config.py             # Groq + LangChain LLM setup
│   │   ├── schedule_agent.py         # Schedule Recommendation Agent
│   │   ├── budget_agent.py           # Budget Analysis Agent
│   │   └── preference_agent.py       # Preference Analysis Agent
│   │
│   └── scheduler/
│       ├── __init__.py
│       └── jobs.py                    # APScheduler jobs (weekly digest, reminders)
│
└── frontend/
    ├── package.json
    ├── vite.config.ts
    ├── tailwind.config.js
    ├── postcss.config.js
    ├── tsconfig.json
    ├── index.html
    │
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── index.css
        │
        ├── lib/
        │   ├── api.ts                 # Axios instance + interceptors
        │   └── utils.ts               # cn() helper, formatters
        │
        ├── context/
        │   └── AuthContext.tsx        # auth state, login/logout/register
        │
        ├── components/
        │   ├── ui/                    # shadcn components (button, card, dialog, etc.)
        │   ├── layout/
        │   │   ├── Navbar.tsx
        │   │   ├── Sidebar.tsx
        │   │   └── ProtectedRoute.tsx
        │   ├── planner/
        │   │   ├── WeeklyCalendar.tsx
        │   │   ├── MealSlot.tsx
        │   │   ├── MealSelectorDialog.tsx
        │   │   └── RepeatWeekButton.tsx
        │   ├── budget/
        │   │   └── BudgetTracker.tsx
        │   ├── ai/
        │   │   └── AISuggestionCard.tsx
        │   └── restaurant/
        │       ├── RestaurantForm.tsx
        │       └── MenuItemTable.tsx
        │
        ├── pages/
        │   ├── LandingPage.tsx
        │   ├── LoginPage.tsx
        │   ├── RegisterPage.tsx
        │   ├── CustomerDashboard.tsx
        │   ├── WeeklyPlannerPage.tsx
        │   ├── RestaurantDashboard.tsx
        │   ├── MenuManagementPage.tsx
        │   └── ProfilePage.tsx
        │
        ├── types/
        │   └── index.ts               # shared TS interfaces
        │
        └── hooks/
            ├── useSchedules.ts
            ├── useRestaurants.ts
            └── useAIRecommendations.ts
```

## Architecture Notes

- **Auth flow**: JWT access tokens (role embedded as claim: `customer` | `restaurant_admin`). `auth/dependencies.py` exposes `get_current_user` and `require_role("restaurant_admin")` as FastAPI dependencies for role guards.
- **DB access**: SQLAlchemy ORM models in `models/`, Pydantic schemas in `schemas/` for request/response validation, business logic isolated in `services/` (routers stay thin).
- **AI layer**: `agents/` holds three LangChain agent definitions (Schedule Recommendation, Budget Analysis, Preference Analysis), all using `ChatGroq` (Llama model via Groq API). `services/ai_service.py` is the single entry point the API layer calls — it composes agent outputs into a unified recommendation payload.
- **Scheduler**: APScheduler runs as a background process inside the FastAPI lifespan, used for periodic jobs (e.g., generating weekly AI suggestions ahead of time, computing budget summaries).
- **Frontend**: Vite + React + TS, Tailwind + shadcn/ui for design system, React Router for page navigation, Axios instance with interceptor to attach JWT and handle 401 redirects. Role-based route protection via `ProtectedRoute`.

## Build Order (delivery plan)

1. PostgreSQL schema (DDL) ✅ next
2. Backend: database connection, models, schemas
3. Backend: auth (hashing, JWT, dependencies, router)
4. Backend: CRUD APIs (restaurants, menu items, schedules, order history, budget)
5. Backend: AI agents + service layer
6. Backend: scheduler + main.py + requirements.txt
7. Frontend: config files (vite, tailwind, tsconfig, package.json)
8. Frontend: core (api lib, auth context, routing, layout)
9. Frontend: pages (landing, auth, dashboards, planner, restaurant admin)
10. Frontend: planner/budget/AI components
