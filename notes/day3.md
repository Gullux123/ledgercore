# Day 3 – Authentication and Automated Testing

## 1. Password Security
- Implemented password hashing using bcrypt.
- Implemented password verification.
- Passwords are never stored in plain text.

## 2. JWT Authentication
- Implemented JWT access token generation using PyJWT.
- Used HS256 signing algorithm.
- Added token expiration.
- Implemented token decoding and validation.

## 3. Authentication API
Implemented the following endpoints:

| Method | Endpoint | Description |
|---|---|---|
| POST | `/v1/auth/register` | Register a user |
| POST | `/v1/auth/login` | Authenticate and obtain JWT |
| GET | `/v1/auth/me` | Retrieve authenticated user's profile |

## 4. Automated Testing
- Created authentication API tests.
- Tested successful and duplicate registration.
- Tested successful and failed login.
- Tested protected endpoints with valid, missing and invalid tokens.
- Tested password hashing and JWT security.
- Tested database constraints and health endpoint.

## 5. Test Database Isolation
- Created a separate MySQL database named `ledgercore_test`.
- Configured pytest fixtures to use the test database.
- Used SQLAlchemy transaction rollback to isolate test data.
- Automatically created and dropped test tables during test sessions.
- Verified that test tables were cleaned up after execution.

## 6. Test Results
- Total tests: 16
- Passed: 16
- Failed: 0

**Status:** Authentication and automated testing milestone completed.