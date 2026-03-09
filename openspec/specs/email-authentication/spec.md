# email-authentication Specification

## Purpose
TBD - created by archiving change build-message-reply-agent-mvp. Update Purpose after archive.
## Requirements
### Requirement: Users can register with email credentials
The system SHALL allow a visitor to create an account using a unique email address, a password that satisfies the configured complexity rules, and an optional display name.

#### Scenario: Successful registration
- **WHEN** a visitor submits a valid email, a valid password, and an optional display name to the registration endpoint
- **THEN** the system creates a user account, stores the password as a hash, and returns the created user profile without exposing the password hash

#### Scenario: Duplicate email is rejected
- **WHEN** a visitor submits a registration request with an email that already exists
- **THEN** the system rejects the request with a validation error that explains the email is already in use

#### Scenario: Invalid credentials are rejected at registration
- **WHEN** a visitor submits an invalid email format or a password that does not satisfy the configured rules
- **THEN** the system rejects the request and returns clear field-level validation errors

### Requirement: Users can sign in and access their current profile
The system SHALL allow a registered user to obtain a bearer token using the configured email login flow and SHALL expose the current authenticated user profile through a protected endpoint.

#### Scenario: Successful login
- **WHEN** a registered user submits the correct email and password to the JWT login endpoint
- **THEN** the system returns a bearer access token that can be used on protected API requests

#### Scenario: Invalid login is rejected
- **WHEN** a registered user submits an incorrect password or an unknown email to the JWT login endpoint
- **THEN** the system rejects the request and does not issue an access token

#### Scenario: Authenticated user reads current profile
- **WHEN** a signed-in user calls the current user endpoint with a valid bearer token
- **THEN** the system returns the user's email, display name, and active account metadata

### Requirement: Login form supports password visibility toggle
The system SHALL provide a password visibility toggle on the login form so that a user can switch the password field between masked and plain-text display without changing the current field value.

#### Scenario: Password is hidden by default on login form
- **WHEN** a visitor opens the login page
- **THEN** the password field is rendered in masked mode

#### Scenario: Visitor can reveal the entered password
- **WHEN** a visitor clicks the password visibility toggle while the password field is masked
- **THEN** the login form displays the current password value in plain text without clearing or changing the value

#### Scenario: Visitor can hide the password again before submission
- **WHEN** a visitor clicks the password visibility toggle while the password field is visible
- **THEN** the login form returns the password field to masked mode and keeps the current value available for submission

### Requirement: Registration form supports password visibility toggle
The system SHALL provide a password visibility toggle on the registration form so that a user can switch the password field between masked and plain-text display without changing the current field value. The toggle behavior SHALL be identical to the login form's password visibility toggle.

#### Scenario: Password is hidden by default on registration form
- **WHEN** a visitor opens the registration page
- **THEN** the password field is rendered in masked mode

#### Scenario: Visitor can reveal the entered password on registration form
- **WHEN** a visitor clicks the password visibility toggle while the password field is masked
- **THEN** the registration form displays the current password value in plain text without clearing or changing the value

#### Scenario: Visitor can hide the password again on registration form
- **WHEN** a visitor clicks the password visibility toggle while the password field is visible
- **THEN** the registration form returns the password field to masked mode and keeps the current value available for submission

