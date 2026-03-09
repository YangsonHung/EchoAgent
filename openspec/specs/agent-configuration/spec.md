# agent-configuration Specification

## Purpose
TBD - created by archiving change build-message-reply-agent-mvp. Update Purpose after archive.
## Requirements
### Requirement: Users can manage agent settings
The system SHALL allow each authenticated user to read and update a single agent settings profile containing persona, reply style, active platform, automatic reply state, and default model selection.

#### Scenario: Read agent settings
- **WHEN** an authenticated user requests the agent settings resource
- **THEN** the system returns the persisted settings for that user or a default settings object when no explicit settings have been saved yet

#### Scenario: Update agent settings
- **WHEN** an authenticated user submits valid changes to persona, reply style, active platform, automatic reply state, or default model
- **THEN** the system persists the changes and returns the updated settings object

#### Scenario: Invalid settings are rejected
- **WHEN** an authenticated user submits an unsupported platform value or an invalid model key reference
- **THEN** the system rejects the request with a validation error and preserves the previously saved settings

### Requirement: Agent settings drive reply defaults
The system SHALL use the persisted agent settings as the default runtime configuration for new automated reply work on behalf of that user.

#### Scenario: Automatic reply state controls runtime eligibility
- **WHEN** the user's agent settings have automatic reply disabled
- **THEN** the system does not enqueue new automated reply jobs for that user's newly synchronized messages

#### Scenario: Platform and model selection drive runtime behavior
- **WHEN** the system creates a new automated reply job for a user
- **THEN** the job uses the active platform and default model defined in that user's agent settings unless an explicit override is supplied

