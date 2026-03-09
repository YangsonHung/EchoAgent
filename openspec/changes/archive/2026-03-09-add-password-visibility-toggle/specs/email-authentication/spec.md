## ADDED Requirements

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
