## ADDED Requirements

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
