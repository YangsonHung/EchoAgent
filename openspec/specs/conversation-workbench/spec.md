# conversation-workbench Specification

## Purpose
TBD - created by archiving change build-message-reply-agent-mvp. Update Purpose after archive.
## Requirements
### Requirement: Users can browse conversations and messages
The system SHALL provide an authenticated workbench where users can view their synchronized conversations in reverse chronological order and inspect the full message history of a selected conversation.

#### Scenario: Conversation list is ordered by recent activity
- **WHEN** an authenticated user loads the workbench
- **THEN** the system returns the user's conversations sorted by most recent message time first

#### Scenario: User opens a conversation
- **WHEN** an authenticated user selects a conversation from the sidebar
- **THEN** the system returns the conversation details and its stored message history for display in the main panel

### Requirement: Users can switch between automatic and manual reply modes
The workbench SHALL expose the current reply mode for a conversation context and SHALL enforce composer behavior that matches the user's automatic reply setting.

#### Scenario: Automatic mode disables manual composer input
- **WHEN** the workbench is in automatic reply mode
- **THEN** the manual message composer is disabled and the user can observe incoming automated reply progress

#### Scenario: Manual mode enables manual composer input
- **WHEN** the workbench is switched to manual reply mode
- **THEN** the manual message composer becomes available for user input and submission

### Requirement: Users can send manual replies
The system SHALL allow an authenticated user in manual reply mode to submit a reply message for a selected conversation and SHALL persist the resulting message and send status.

#### Scenario: Successful manual send
- **WHEN** an authenticated user submits a manual reply in manual mode
- **THEN** the system stores the message, dispatches it to the platform send flow, and updates the message status for the workbench

#### Scenario: Manual send is blocked in automatic mode
- **WHEN** an authenticated user attempts to submit a manual reply while automatic mode is active
- **THEN** the system rejects the submission and does not create a manual message

