# Spec Delta

## ADDED Requirements

### Requirement: Collector Templates File Discovery and Inspection API
The system SHALL expose RESTful endpoints under `/api/v1/collectors` allowing clients to query, list, and inspect file-driven collector templates discovered in the `collectors/` directory. The list endpoint SHALL return metadata for all valid templates including template name, target platform, description, command count, and source file name. The detail endpoint SHALL return the complete template structure including the full list of commands with resolved timeouts, criticality flags, and descriptions.

#### Scenario: Listing all available collector templates
- **WHEN** a client submits a GET request to `/api/v1/collectors`
- **THEN** the system SHALL scan the `collectors/` directory on disk, parse all YAML files, and return an HTTP 200 response with a JSON array of template summaries, ordered deterministically.

#### Scenario: Retrieving detailed information for a specific collector template
- **WHEN** a client submits a GET request to `/api/v1/collectors/{name}` with an existing template identifier (e.g. `cisco-default-inspection`)
- **THEN** the system SHALL return an HTTP 200 response containing the template details, including full metadata, default timeout, and the list of commands with their individual timeout and criticality settings.

#### Scenario: Requesting a non-existent collector template
- **WHEN** a client submits a GET request to `/api/v1/collectors/{name}` for a template that does not exist in the `collectors/` directory
- **THEN** the system SHALL return an HTTP 404 Not Found error with a clear error message.
