# Spec Delta

## MODIFIED Requirements

### Requirement: Agent Collaborative Cockpit and Gate Morphing
The system SHALL provide an AI SRE Cockpit workspace featuring a natural language intent input dock, dynamic agent message feeds supporting both Single Agent mode (unified full-stack SRE persona) and Dual Agent mode (distinguishing Network Agent and Host Agent), code preview blocks with SHA-256 digests, typing indicator waves, dynamic tool execution progress items with expandable command stdout details, persistent change ticket proposal cards linked to real Temporal `ChangeRun` workflows, and inline production security gate cards. The workspace SHALL include a collapsible left Session History Drawer allowing operators to switch between multiple persisted conversation threads (categorized by Today, Yesterday, and Earlier), initiate new sessions via a "+ New Chat" action, view message counters, and perform inline session renaming and deletion. The cockpit client SHALL stream tokens, tool calls, tool results, and tickets in real time from the backend `POST /api/v1/agent/chat` SSE endpoint while automatically associating requests with the active `session_id`. When loading an existing session, the system SHALL restore historical messages, executed tool steps, and ticket states without synthetic mock fixtures. The system SHALL render agent narrative text using a GitHub Flavored Markdown (GFM) pipeline with HTML sanitization, supporting structured responsive tables with horizontal scrolling, unordered/ordered lists, blockquotes, headings, and inline code, styled consistent with the active skin palette. When a gate card or change ticket is presented, the system SHALL support one-click Approve or Reject actions, dynamically morphing the card into a confirmed success or blocked alert state and synchronizing the pending count in the sidebar. When no conversation messages exist in the current session, the workspace SHALL render an idle readiness state featuring the official hzrukaze brand geometric logo and active agent mode guidance without synthetic pre-filled conversation history.

#### Scenario: Displaying idle state in Live mode
- **WHEN** user enters the Agent Cockpit workspace with no prior messages
- **THEN** the workspace renders the official hzrukaze geometric cube brand logo, displays neutral "AI 运维交互座舱就绪" guidance, matching the active agent mode without hardcoding "双 Agent"

#### Scenario: Streaming live LLM response
- **WHEN** user dispatches a message in the Cockpit dock
- **THEN** the client subscribes to the backend `/api/v1/agent/chat` SSE stream and renders tokens progressively with typing wave indicators until completion

#### Scenario: Rendering interactive tool execution feedback
- **WHEN** the stream emits a `tool_call` event during Agent reasoning
- **THEN** the message feed displays a collapsible tool progress banner indicating the active tool name, target device, and executed command, expanding to display stdout output when the corresponding `tool_result` event arrives

#### Scenario: Rendering real change ticket card
- **WHEN** the stream emits a `ticket` event containing a newly generated `trace_id`
- **THEN** the message feed renders a dedicated change ticket card with target device, command count, pending approval state, and a link to view the live workflow timeline in the Workflow Monitor

#### Scenario: Rendering structured GFM tables in Agent responses
- **WHEN** an AI response contains Markdown table syntax (`| Header | ... |`)
- **THEN** the system parses and renders a structured HTML table with styled header rows, alternating zebra backgrounds matching `--theme-bg-card-secondary`, subtle borders matching `--theme-border`, and wraps the table in a responsive horizontal-scroll container preventing layout overflow

#### Scenario: Sanitizing rich Markdown content
- **WHEN** an AI response contains raw HTML tags or potentially malicious script injection vectors
- **THEN** the rendering pipeline purifies the HTML output via DOMPurify before mounting into the view DOM, preserving safe formatting while neutralizing script execution risks

#### Scenario: Approving high-risk change gate
- **WHEN** user clicks "Approve and Release" on an inline security gate card
- **THEN** the button enters loading state, the card smoothly morphs into a green verified banner, sends the approval signal to the workflow engine, and decrements the global pending approval badge counter to zero

#### Scenario: Rejecting high-risk change gate
- **WHEN** user clicks "Reject Change" on an inline security gate card
- **THEN** the card morphs into a coral-red rejection banner, triggers audit logging of the rejected event, and cancels subsequent execution steps

#### Scenario: Switching between persistent sessions in drawer
- **WHEN** an operator clicks on an existing session item in the Session History Drawer
- **THEN** the Cockpit workspace switches active session context, clears existing feed, fetches historical messages from `/api/v1/agent/sessions/{session_id}`, and displays past turns with preserved formatting and past gate verdicts.

#### Scenario: Creating a new session from drawer
- **WHEN** an operator clicks the "+ New Chat" button in the Session History Drawer
- **THEN** the system resets the active message feed to the clean readiness state, prepares a new conversational container, and updates the drawer list once the first message is sent.

#### Scenario: Deleting a session from drawer
- **WHEN** an operator confirms deletion of a session in the drawer
- **THEN** the system dispatches `DELETE /api/v1/agent/sessions/{session_id}`, removes the session from the list, and falls back to a new clean conversation if the deleted session was currently active.
