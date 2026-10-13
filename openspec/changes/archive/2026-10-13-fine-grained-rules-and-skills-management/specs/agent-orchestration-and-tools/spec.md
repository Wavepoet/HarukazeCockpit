# Spec Delta

## ADDED Requirements

### Requirement: Specialized SRE Domain Skills Registry and Dynamic Prompt Mounting
The system SHALL provide a rich registry of specialized SRE domain skills for Linux server administration and network device management. During agent session initialization and chat turn assembly, the system SHALL dynamically assemble all active skills (including built-in skills and user-imported skills) into the Agent's system prompt instructions section `[已挂载激活的专属运维技能包 (Active SRE Skills)]`.

#### Scenario: Agent reasoning with mounted Linux and network skills
- **WHEN** an operator enables domain skills such as `linux-host-diagnostics` and `network-troubleshooter` and chats with the Agent
- **THEN** the Agent's system prompt incorporates the concrete diagnostic procedures and rules from these skills, guiding the Agent to systematically execute corresponding read-only diagnostics.

#### Scenario: Mounting custom uploaded skill
- **WHEN** an operator uploads a custom markdown skill file via Web and sends an instruction
- **THEN** the custom skill instructions are passed to the chat gateway and mounted into the Agent's runtime prompt context.
