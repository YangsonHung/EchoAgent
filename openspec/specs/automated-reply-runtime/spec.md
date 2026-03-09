# automated-reply-runtime Specification

## Purpose
TBD - created by archiving change build-message-reply-agent-mvp. Update Purpose after archive.
## Requirements
### Requirement: The system synchronizes remote messages into local conversations
The system SHALL synchronize remote platform messages into the local store using either incremental mode or full synchronization mode and SHALL prevent duplicate local message creation.

#### Scenario: Incremental synchronization appends new messages
- **WHEN** a platform connection is configured for incremental synchronization and new remote messages are available after the stored cursor
- **THEN** the system stores only the newly fetched messages and updates the conversation cursor

#### Scenario: Full synchronization deduplicates messages
- **WHEN** a platform connection is configured for full synchronization and the RPC endpoint returns the complete remote message history
- **THEN** the system deduplicates messages by remote identifier or fingerprint before storing new records

### Requirement: The system creates automated replies from synchronized messages
The system SHALL create automated reply jobs for eligible synchronized messages, build reply context from the conversation history and agent settings, and generate reply content using the configured model gateway.

#### Scenario: Eligible message creates reply job
- **WHEN** a new synchronized message belongs to a user whose automatic reply setting is enabled
- **THEN** the system creates a reply job linked to the conversation and triggering message

#### Scenario: Reply generation uses persisted context
- **WHEN** the system generates reply content for a reply job
- **THEN** it uses the stored conversation history, agent persona, reply style, active platform, and selected model to produce the reply

### Requirement: The system streams automated reply progress to the workbench
The system SHALL publish streaming events for in-progress automated reply generation so connected clients can render reply progress in real time.

#### Scenario: Streaming chunks are published during generation
- **WHEN** the model gateway returns streamed reply chunks for an active reply job
- **THEN** the system publishes ordered stream events for the corresponding conversation and exposes them through the conversation events endpoint

#### Scenario: Stream completion is signaled
- **WHEN** automated reply generation finishes successfully or fails
- **THEN** the system publishes a terminal event that identifies the final status of the reply job

### Requirement: The system sends replies and tracks delivery state
The system SHALL send completed automated replies to the configured platform and SHALL record success, failure, and retry state for operational visibility.

#### Scenario: Successful reply delivery
- **WHEN** an automated reply is generated successfully and the platform send request succeeds
- **THEN** the system marks the reply job and persisted reply message as sent

#### Scenario: Failed reply delivery is retried or surfaced
- **WHEN** reply delivery fails because of an RPC or provider error
- **THEN** the system records the failure, increments retry state according to policy, and exposes the failed status to operators and the workbench

