# Spec Delta: device-adapters-and-protocols

## ADDED Requirements

### Requirement: Pre-Execution Security Rule Interception Hook
The device adapter gateway SHALL evaluate all commands against the active security rule engine before opening or dispatching to underlying adapters, halting prohibited commands immediately and raising approval interrupts for sensitive operations.

#### Scenario: Prohibited command execution blocked
- **WHEN** a command matching an enabled `BLOCK` rule is dispatched via `DeviceAdapterGateway.execute_command`
- **THEN** the gateway SHALL abort execution, record a blocked audit record, and raise `SecurityBlockError` without communicating with the target device.

#### Scenario: Sensitive command requires approval interrupt
- **WHEN** a command matching an enabled `REQUIRE_APPROVAL` rule is dispatched
- **THEN** the gateway SHALL interrupt execution, generate approval ticket context, and raise `ApprovalRequiredError` to facilitate workflow suspension.

#### Scenario: Authorized command proceeds to execution
- **WHEN** a command evaluates to `ALLOW` (or falls through under default permissive mode)
- **THEN** the gateway SHALL proceed with normal adapter resolution, connection establishment, command dispatch, and session logging.
