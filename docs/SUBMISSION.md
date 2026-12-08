# Module 31 requirement map

| Requirement | Implementation |
|---|---|
| Python/OOP, Django, DRF, SQLite | `backend/restaurant/models.py`, serializers, `OrderService`, API viewsets |
| Registration/login/logout/password hashing | Django User, password validators, token authentication |
| Role authorization | manager permissions, owner-scoped orders/cart; tests verify denial |
| Category CRUD | `/api/categories/`, React Categories screen |
| Menu CRUD/images/availability | `/api/foods/`, upload validation, React Menu management |
| Table CRUD/status/capacity | `/api/tables/`, React Table management, checkout claim/release |
| Cart add/update/remove/totals | `/api/cart/`, server calculation, React Cart |
| Orders/snapshots/status/history | Order/OrderItem, transactional service, React order pages |
| Bill/payment method/status | Payment model, bill endpoint, simulated manager pay action |
| Dashboard/reports | `/api/dashboard/`, React Overview and Sales report |
| Customer information management | manager Customer directory/editor, own Profile |
| React/Router/fetch/responsive/errors | `frontend/src/main.jsx`, `style.css` |
| Migrations and dependency files | initial migration, requirements, npm lockfile |
| Setup documentation | root README |
| Meaningful history | local development commits, portable Git bundle in ZIP |
| GitHub repository URL | https://github.com/FahadAhammed19/restaurant-management-system |
| Screenshots | Pending: preview infrastructure unavailable |
| Short demonstration | Recording outline provided; video recording pending |

## Before submitting

- Run the README setup on a computer with Python and Node.
- Verify the running UI and capture real screenshots/video.
- Both source folders are published in the public repository linked above.
- Open the repository in an incognito/private browser window to verify your teacher can access it.
- Submit the repository URL plus screenshots and recording. Do not claim a static frontend link is a working backend deployment.
