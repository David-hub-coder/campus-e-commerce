# DuKa

Shop smarter with a secure marketplace built for students and staff. Find everything you need in one place!

This is a secure Flask + SQLite e-commerce application that has been comprehensively documented with docstrings and inline comments to demonstrate secure implementation choices for authentication, RBAC, product CRUD, shopping cart flows, and order placement.

## Database Schema

### User
- `id` INTEGER PRIMARY KEY
- `username` VARCHAR(80) UNIQUE NOT NULL
- `email` VARCHAR(120) UNIQUE NOT NULL
- `password` VARCHAR(255) NOT NULL
- `role` VARCHAR(20) NOT NULL
- `created_at` DATETIME

### Product
- `id` INTEGER PRIMARY KEY
- `name` VARCHAR(120) NOT NULL
- `description` TEXT NOT NULL
- `price` FLOAT NOT NULL
- `stock` INTEGER NOT NULL
- `created_at` DATETIME

### CartItem
- `id` INTEGER PRIMARY KEY
- `user_id` INTEGER FK -> User.id
- `product_id` INTEGER FK -> Product.id
- `quantity` INTEGER NOT NULL
- Unique constraint on (`user_id`, `product_id`)

### Order
- `id` INTEGER PRIMARY KEY
- `user_id` INTEGER FK -> User.id
- `total_amount` FLOAT NOT NULL
- `status` VARCHAR(40) NOT NULL
- `created_at` DATETIME

### OrderItem
- `id` INTEGER PRIMARY KEY
- `order_id` INTEGER FK -> Order.id
- `product_id` INTEGER FK -> Product.id
- `quantity` INTEGER NOT NULL
- `price_at_purchase` FLOAT NOT NULL

## Secure Design Choices
- SQLAlchemy ORM queries instead of unsafe string-built SQL.
- Bcrypt password hashing.
- Role-based access control for admin routes.
- CSRF token validation on all state-changing forms.
- Input validation for registration, product CRUD, and cart actions.
- Session hardening with `HttpOnly`, `SameSite=Lax`, and server-side session renewal on login.
- POST-only destructive actions.

## Project Structure
- `app/models.py`: database models.
- `app/routes/auth.py`: registration, login, logout.
- `app/routes/shop.py`: catalog, cart, checkout, orders.
- `app/routes/admin.py`: admin dashboard, product CRUD, user role management.
- `app/utils/security.py`: CSRF and authorization helpers.
- `app/templates/`: HTML templates.
- `app/static/css/styles.css`: custom styling.
- `init_db.py`: resets and seeds demo data.

## Run
1. `python -m pip install -r requirements.txt`
2. `python init_db.py`
3. `python run.py`

## Demo Accounts
- Admin: `admin / Admin123!`
- Customer: `alice / Customer123!`

## Suggested Documentation Sections
- Security improvements: compare unsafe SQL, plaintext passwords, missing auth checks, and no CSRF protection against the final secure implementation.
- Technology choices: explain Flask for lightweight backend routing, SQLAlchemy for safer data access, SQLite for simple academic deployment, and bcrypt for password security.
- Testing strategy: cover unit tests for auth/authorization, manual negative tests for CSRF and access control, and functional tests for product and order workflows.
