# Project Setup and Installation

## 1. Clone the Repository

Clone the course project:

```bash
git clone git@github.com:ps22373/assignment14.git
cd assignment14
```

---

## 2. Create and Activate a Virtual Environment

(Optional but recommended)

```bash
python3 -m venv venv
source venv/bin/activate   # Mac/Linux
venv\Scripts\activate.bat  # Windows
```

## 3. Install Required Packages

```bash
pip install -r requirements.txt
```

---

## 4. Run the Application Using Docker Compose

Make sure Docker Desktop is installed and running.

Build and start the application and its configured services:

``` bash
docker compose up --build
```

Once the containers are running, access the following:

| Service        | URL          |
| -------------- | ------------ |
| FastAPI Application          | http://localhost:8000 |
| Interactive API Documentation (Swagger)  | http://localhost:8000/docs |
| Registration Page  | http://localhost:8000/register      |
| Login Page  | http://localhost:8000/login      |
| pgAdmin  | http://localhost:5050      |


The registration page allows new users to create an account. The login page allows registered users to authenticate using their email and password.

The application uses JWT authentication. After successful login, the frontend stores the authentication token in the browser's local storage.

To stop the application:
```bash
docker compose down
```

---

## 5. Run Tests Locally

Run the tests:
```bash
pytest
```

To generate a test coverage report:

```bash
pytest --cov --cov-report=term-missing
```

---

## 6. Run Playwright E2E Tests

The project uses Playwright to test the registration and login pages through an actual browser.

First, make sure to install the project dependencies:

```bash
pip install -r requirements.txt
```

Install the Chromium browser required by Playwright:

```bash
playwright install chromium
```

Run the Playwright authentication E2E tests:

```bash
pytest tests/e2e/test_auth_playwright.py -v
```

The E2E tests cover the following scenarios:
- Successful registration using valid user information.
- Successful login using correct credentials.
- Registration with a password that does not meet the minimum length requirement.
- Login using an incorrect password.

The tests verify that the frontend displays the appropriate success or error messages after form submission.

To run all E2E tests:

```bash
pytest tests/e2e/ -v
```

 ---

## 7. Docker Hub

The project Docker image is available at:

https://hub.docker.com/r/ps223/assignment13

To pull the image:
```bash
docker pull ps223/assignment14:latest
```