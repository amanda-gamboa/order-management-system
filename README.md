# Order Management System

A backend order management API built with Python, FastAPI, Pydantic, SQLAlchemy, and MySQL. The project is designed to manage online orders for digital products, including customer management, product catalog, order processing, and Stripe payment integration.

The application focuses on relational database integrity and a layered architecture. Its scope does not include physical inventory management, warehouse stock tracking, or shipping operations.

## Overview

The application separates HTTP endpoints, business logic, data access, request validation, and database models into distinct layers.

SQLAlchemy ORM models define the database structure, while relational constraints enforce data integrity at the database level.

Alembic manages database schema changes through version-controlled migrations.

Application-specific exceptions handle business rule violations and are translated into appropriate HTTP responses by a centralized exception handler.

Payment processing is handled through a payment gateway abstraction integrated with Stripe Checkout and idempotent webhook processing.

The API is currently under development.

## Technologies

- **Python** — Core programming language.
- **FastAPI** — REST API development.
- **Pydantic** — Request validation and response schemas.
- **SQLAlchemy** — ORM and database interaction.
- **Alembic** — Database schema migrations.
- **MySQL** — Relational database.
- **pytest** — Unit and integration testing.
- **Docker** — Application containerization and multi-container development environment using Docker Compose.
- **Git and GitHub** — Version control and source code management.
- **Stripe** — Payment processing and webhook signature verification.

## Architecture

The application follows a layered architecture that separates responsibilities across the following components.

```text
.
├── app/
│   ├── api/
│   │   ├── endpoints/
│   │   └── dependencies.py
│   ├── core/
│   ├── models/
│   ├── payments/
│   ├── repositories/
│   ├── schemas/
│   ├── services/
│   ├── main.py
│   └── product_types.py
├── docker/
│   └── mysql/
│       └── init/
│           └── init_test_db.sql
├── migrations/
│   ├── env.py
│   └── versions/
└── tests/
    ├── unit/
    └── integration/
```

### Component Responsibilities

- **API Endpoints:** Define HTTP routes and handle incoming requests.
- **Dependencies:** Provide shared dependencies, including database sessions, payment gateway instances, raw webhook payloads, and Stripe credential validation.
- **Core:** Contains application configuration, database connection setup, and application-specific exceptions.
- **Models:** Define the database structure using SQLAlchemy ORM models.
- **Payments:** Define the payment gateway interface (`Protocol`) and its Stripe Checkout implementation.
- **Repositories:** Handle database access and persistence operations.
- **Schemas:** Validate request data and define response structures using Pydantic.
- **Services:** Coordinate business logic and data access.
- **Main Application:** Initializes the application, registers its routers, and configures centralized exception handling.
- **Product Types:** Defines the supported product types.
- **Unit Tests:** Test individual components in isolation.
- **Integration Tests:** Verify interactions between application components and the database.
- **Migrations:** Store version-controlled database schema migrations managed by Alembic.
- **Docker Configuration:** Defines the application and database containers, their configuration, networking, and persistent storage using Docker and Docker Compose.
- **Database Initialization:** Contains the MySQL initialization script used to create the dedicated testing database and grant the required permissions.

This separation of responsibilities makes the application easier to maintain and extend.

### Exception Handling

The application defines custom exceptions in `app/core/exceptions.py` to represent business rule violations.

These exceptions share a common `ApplicationError` base class and cover the following situations:

- **CustomerNotFoundError:** Raised when one or more customers do not exist.
- **CustomerInactiveError:** Raised when one or more customers exist but are inactive.
- **ProductNotFoundError:** Raised when one or more products do not exist.
- **ProductInactiveError:** Raised when one or more products exist but are inactive.
- **DuplicateOrderProductError:** Raised when the same product appears more than once within an order.
- **OrderNotFoundError:** Raised when an order cannot be found in the database.
- **OrderNotPayableError:** Raised when an order cannot be paid in its current state.
- **InvalidPaymentAmountError:** Raised when an order has an invalid payment amount.

A centralized exception handler in the main application translates these exceptions into HTTP responses:

| Exception | HTTP Status |
|---|---|
| `CustomerNotFoundError` | `404 Not Found` |
| `ProductNotFoundError` | `404 Not Found` |
| `CustomerInactiveError` | `409 Conflict` |
| `ProductInactiveError` | `409 Conflict` |
| `DuplicateOrderProductError` | `422 Unprocessable Content` |
| `OrderNotFoundError` | `404 Not Found` |
| `OrderNotPayableError` | `409 Conflict` |
| `InvalidPaymentAmountError` | `422 Unprocessable Content` |

## Database Design

The database uses a relational model consisting of five main entities.

### Customer

Represents a customer.

The model includes:

- Unique identifier.
- First and last name.
- Unique email address.
- Optional phone number.
- Creation timestamp.
- Active status.

### Product

Represents a digital product available for inclusion in orders.

The model includes:

- Unique identifier.
- Name.
- Product type.
- Price.
- Creation timestamp.
- Active status.

A database constraint prevents negative product prices.

### Order

Represents an order placed by a customer.

The model includes:

- Unique identifier.
- Customer reference.
- Creation timestamp.
- Total price.
- Order status.

Each order references a customer through a foreign key.

Orders have three possible statuses:

- **Pending:** Initial status assigned when an order is created.
- **Paid:** Indicates that the order has been paid.
- **Cancelled:** Indicates that the order has been cancelled.

A database constraint prevents negative order totals.

### OrderProduct

Represents a product included in an order.

The model includes:

- Order reference.
- Product reference.
- Quantity.
- Unit price at the time the order was created.

The combination of order and product identifiers forms a composite primary key, ensuring that each product appears at most once within an order.

The unit price is stored independently of the current product price, preserving the price at the time the order was created.

Database constraints prevent invalid quantities and negative unit prices.

### Payment

Represents a payment attempt associated with an order.

The model includes:

- Unique identifier.
- Order reference.
- Payment provider name (e.g., `stripe`).
- External provider reference (e.g., Stripe Checkout Session ID).
- Webhook event identifier that triggered the final status update.
- Payment status (`pending`, `paid`, or `expired`).
- Creation, payment confirmation, and expiration timestamps.

Each payment references an order through a foreign key.

Payments have three possible statuses:

- **Pending:** Initial status assigned when a payment attempt is created.
- **Paid:** Indicates that the payment has been confirmed.
- **Expired:** Indicates that the checkout session expired without completion.

Unique constraints on `(provider, provider_reference)` and `(provider, status_update_event_id)` prevent duplicate checkout sessions and ensure webhook idempotency. Database check constraints enforce valid status values and timestamp/event consistency across statuses.

### Data Integrity

The database schema uses relational constraints and defaults to maintain data consistency, including:

- Primary keys.
- Foreign keys.
- Unique constraints.
- Check constraints.
- Default values for applicable fields.

These constraints enforce data integrity at the database level rather than relying exclusively on application-level validation.

## Requirements

The project can be run locally or through Docker.

For local execution, you will need:

- Python.
- MySQL.
- The dependencies listed in `requirements.txt`.

For Docker-based execution, you will need:

- Docker with Docker Compose.

Python and MySQL do not need to be installed locally when using Docker, as the application and database run inside containers.

## Installation and Setup

### Local Setup

#### 1. Clone the Repository

```bash
git clone https://github.com/amanda-gamboa/order-management-system
cd order-management-system
```

#### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment.

**Windows:**

```bash
.venv\Scripts\activate
```

**Linux/macOS:**

```bash
source .venv/bin/activate
```

#### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

#### 4. Configure the Database Connection

Create the application database in MySQL.

```sql
CREATE DATABASE order_management_db;
```

Create a `.env` file in the repository root using `.env.example` as a reference. Adjust the database connection values according to your local MySQL configuration, and set `PAYMENT_CURRENCY`, `APP_BASE_URL`, `STRIPE_SECRET_KEY`, and `STRIPE_WEBHOOK_SECRET` if testing Stripe payments (Stripe credentials are optional if running the API without payment endpoints enabled).

#### 5. Apply Database Migrations

The project uses Alembic to manage database schema changes.

After creating the MySQL database and configuring the connection, run the following command from the repository root:

```bash
alembic upgrade head
```

This applies all pending migrations and brings the database schema to the latest revision.

Alembic creates the tables and tracks the applied migration versions in the `alembic_version` table.

#### 6. Run the Application

From the repository root, start the development server:

```bash
uvicorn app.main:app --reload
```

Once the server is running, the interactive API documentation is available at:

http://127.0.0.1:8000/docs

### Docker Setup

#### 1. Configure Environment Variables

Create your local `.env` file from the example:

```bash
cp .env.example .env
```

Update the values in `.env` according to your environment.

The `.env` file contains local configuration and must not be committed to version control.

Stripe credentials (`STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET`) are optional to allow starting the API without payment integration; if omitted, payment endpoints return `503 Service Unavailable`.

#### 2. Build and Start the Containers

```bash
docker compose up -d --build
```

This command builds the API image and starts the application and MySQL containers.

#### 3. Apply Database Migrations

Once the database is running, apply the migrations:

```bash
docker compose exec api alembic upgrade head
```

#### 4. Access the API Documentation

The interactive API documentation is available at:

http://localhost:8000/docs

### Docker Configuration

Docker Compose manages three services:

- **db:** Runs MySQL and stores database data in a volume.
- **api:** Runs the FastAPI application using Uvicorn with automatic reload enabled for development.
- **test:** Runs the test suite independently from the API service, using a dedicated testing database.

The MySQL service includes a health check to ensure the database is ready before dependent services start.

The database initialization script at `docker/mysql/init/init_test_db.sql` creates the testing database and grants the application user the required permissions.

MySQL initialization scripts are executed only when the database data directory is first initialized. Subsequent container restarts do not execute these scripts again.

## API Endpoints

The API currently supports individual and bulk customer, product, and order creation, as well as Stripe Checkout payment initiation and webhook processing.

### Customers

#### Create a Customer

Creates a new customer.

- **Method:** `POST`
- **Endpoint:** `/customers/`
- **Request Schema:** `CustomerCreate`
- **Success Status:** `201 Created`
- **Response Schema:** `CustomerResponse`

Pydantic validates the incoming request data before the service layer processes it.

The response includes the generated customer identifier and other fields defined by the response schema.

#### Create Multiple Customers

Creates multiple customers in a single request.

- **Method:** `POST`
- **Endpoint:** `/customers/bulk`
- **Request Body:** A list of customer creation objects
- **Success Status:** `201 Created`
- **Response Schema:** A list of `CustomerResponse` objects

Pydantic validates the request data, and the service and repository layers coordinate the creation and persistence of the customers.

### Products

#### Create a Product

Creates a new digital product.

- **Method:** `POST`
- **Endpoint:** `/products/`
- **Request Schema:** `ProductCreate`
- **Success Status:** `201 Created`
- **Response Schema:** `ProductResponse`

Pydantic validates the incoming request data before the service layer processes it.

The response includes the generated product identifier and other fields defined by the response schema.

#### Create Multiple Products

Creates multiple digital products in a single request.

- **Method:** `POST`
- **Endpoint:** `/products/bulk`
- **Request Body:** A list of product creation objects
- **Success Status:** `201 Created`
- **Response Schema:** A list of `ProductResponse` objects

Pydantic validates each product in the request. The service and repository layers coordinate the creation and persistence of the products.

Empty bulk creation requests are rejected.

### Orders

#### Create an Order

Creates a new order for an existing active customer.

- **Method:** `POST`
- **Endpoint:** `/orders/`
- **Request Schema:** `OrderCreate`
- **Success Status:** `201 Created`
- **Response Schema:** `OrderResponse`

The request includes a customer identifier and a list of products with their respective IDs and quantities.

Before creating the order, the service layer validates that:

- No product appears more than once within the order.
- The customer exists and is active.
- All requested products exist and are active.

The order total is calculated using the current product prices retrieved from the database. The unit price of each product is stored in the corresponding order product record, preserving the price at the time the order was created.

New orders are created with a default `pending` status.

The response includes the generated order identifier, associated products, quantities, recorded unit prices, calculated total, creation timestamp, and current status.

**Error Responses:**

| HTTP Status | Description |
|---|---|
| `404 Not Found` | Customer or product does not exist. |
| `409 Conflict` | Customer or product is inactive. |
| `422 Unprocessable Content` | Duplicate products within the order. |

#### Create Multiple Orders

Creates multiple orders in a single request.

- **Method:** `POST`
- **Endpoint:** `/orders/bulk`
- **Request Body:** A list of `OrderCreate` objects
- **Success Status:** `201 Created`
- **Response Schema:** A list of `OrderResponse` objects

The service layer validates all customers and products involved in the submitted orders, checking that they exist and are active.

It also detects duplicate products within individual orders. The same product can appear in different orders, but it cannot appear more than once within the same order.

Product identifiers and customer identifiers are collected and validated in batches to avoid unnecessary repeated database queries.

Each order total is calculated using the current product prices retrieved from the database, and the corresponding unit prices are stored in the order product records.

All orders are persisted together within a single database transaction. If an operation fails, the transaction is rolled back.

Empty bulk creation requests are rejected.

**Error Responses:**

| HTTP Status | Description |
|---|---|
| `400 Bad Request` | The order list is empty. |
| `404 Not Found` | One or more customers or products do not exist. |
| `409 Conflict` | One or more customers or products are inactive. |
| `422 Unprocessable Content` | Duplicate products within one or more orders. |

### Payments

#### Create a Payment

Initiates a payment for an existing pending order and returns a Stripe Checkout URL.

- **Method:** `POST`
- **Endpoint:** `/payments/`
- **Request Schema:** `PaymentCreate`
- **Success Status:** `201 Created`
- **Response Schema:** `PaymentResponse`

Before initiating checkout, the service layer locks the order row and validates that:

- The order exists.
- The order is in `pending` status.
- The order total is greater than zero.

It persists a new `pending` payment record, creates a Stripe Checkout Session, stores the provider session reference, and returns the payment details along with the checkout redirect URL.

**Error Responses:**

| HTTP Status | Description |
|---|---|
| `404 Not Found` | Order does not exist. |
| `409 Conflict` | Order is not pending. |
| `422 Unprocessable Content` | Order total is not greater than zero. |
| `503 Service Unavailable` | Stripe payment integration is not configured. |

#### Payment Return

Handles customer redirection after completing Stripe Checkout (`include_in_schema=False`).

- **Method:** `GET`
- **Endpoint:** `/payments/return`
- **Query Parameters:** `checkout_session_id`
- **Success Status:** `200 OK`

Returns a confirmation message alongside the returned `checkout_session_id`.

#### Stripe Webhook

Receives and processes asynchronous Stripe webhook events (`include_in_schema=False`).

- **Method:** `POST`
- **Endpoint:** `/payments/webhook`
- **Success Status:** `200 OK`

Verifies the `stripe-signature` header against `STRIPE_WEBHOOK_SECRET` and processes supported events idempotently using the Stripe event identifier:

- `checkout.session.completed`: Marks both the payment and its associated order as `paid` and records the payment confirmation timestamp.
- `checkout.session.expired`: Marks the payment as `expired` and records the expiration timestamp.

**Error Responses:**

| HTTP Status | Description |
|---|---|
| `400 Bad Request` | Missing or invalid Stripe webhook payload or signature. |
| `503 Service Unavailable` | Stripe payment integration is not configured. |

## Testing

The project includes automated unit and integration tests using pytest.

The test suite covers customer, product, and order schema validation, service logic, and API integration, including:

- Successful customer creation.
- Successful bulk customer creation.
- Successful product creation.
- Successful bulk product creation.
- Successful individual order creation.
- Successful bulk order creation.
- Request data validation for customers, products, and orders.
- Product type normalization and validation.
- Product price validation.
- Order total calculation and historical unit price preservation.
- Customer and product existence and active status validation during individual and bulk order creation.
- Duplicate email handling.
- Duplicate product detection within orders.
- Empty bulk creation requests.
- Database persistence and data integrity.

Integration tests use a dedicated test database to verify database operations without affecting the application database.

### Running Tests Locally

When running the tests without Docker, a dedicated testing database must be created manually in MySQL.

It must be different from the application database.

```sql
CREATE DATABASE test_order_management_db;
```

Make sure the test configuration points to `TEST_DB_NAME` rather than the application database before running the tests.

Run the test suite from the repository root:

```bash
python -m pytest -v
```

### Running Tests with Docker

Docker Compose provides a dedicated test service and initializes the testing database automatically when the MySQL data directory is first created.

Run the test suite with:

```bash
docker compose --profile test run --rm test
```

Both execution methods use a separate testing database to avoid affecting application data.

## Project Status

The project is under active development.

### Implemented

- Layered application architecture.
- SQLAlchemy database models and relational constraints.
- Database connection and environment configuration.
- Database schema migrations using Alembic.
- Centralized application exception handling.
- Custom exceptions for business rule validation during customer, product, and order creation.
- Pydantic request and response schemas for customer creation.
- Customer creation endpoint.
- Bulk customer creation endpoint.
- Pydantic request and response schemas for product creation.
- Product creation endpoint.
- Bulk product creation endpoint.
- Product type normalization and validation.
- Pydantic request and response schemas for order creation.
- Individual order creation endpoint.
- Bulk order creation endpoint.
- Order and product validation, including duplicate product detection.
- Order total calculation and historical unit price preservation.
- Unit and integration tests for customer, product, and order creation operations.
- Dockerfile and Docker Compose configuration.
- MySQL container with persistent data storage.
- Dedicated testing database initialization.
- Dockerized test execution.
- Payment model, database constraints, and Alembic migration.
- Payment gateway abstraction and Stripe Checkout integration.
- Payment initiation endpoint, return route, and idempotent webhook handler.
- Domain exceptions and HTTP error mapping for payment operations.

### Planned

- Order cancellation and refund operations.
- Customer retrieval and update operations.
- Product retrieval and update operations.
- Order retrieval and update operations.