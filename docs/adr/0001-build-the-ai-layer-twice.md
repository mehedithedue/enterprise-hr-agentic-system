# Build the AI layer twice, behind one interface

This is a learning project, so we first write the agent loop, routing, saved chats and pause/resume by hand, then rebuild them with LangChain and LangGraph. Both versions implement `AssistantEngine` and send the same stream parts, so the screens, HR services and tests stay the same and we can compare the two fairly.

## Considered options

- **LangGraph only.** Faster, but it hides the parts we want to understand.
- **Plain Python only.** Leaves out a framework that many teams use.

## Consequences

- The interface must not leak details of either engine.
- Saved chats belong to the engine that created them. We don't convert them.
