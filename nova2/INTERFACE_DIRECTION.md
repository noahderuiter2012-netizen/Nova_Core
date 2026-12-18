# NOVA 2.0 — Interface Direction

**Status:** Visual identity approved: energy orb + electric cyan. Detailed interaction and layout direction in development.
**Product principle:** One intelligent assistant, one consistent identity, available across web, desktop, and mobile.

## 1. Experience goal

NOVA should feel like a capable, general-purpose personal AI system rather than a conventional chatbot. The user describes an outcome in natural language; NOVA reasons about the task, selects available tools, performs permitted steps, and reports the result.

The ambition is broad capability, not a false promise of omnipotence. NOVA must clearly communicate when it lacks access, information, or a required capability. Tool access is modular and permission-controlled.

The interface should evoke the cinematic sophistication of a futuristic personal AI command environment, while maintaining an original visual identity. JARVIS is an inspiration for atmosphere and interaction quality, not for copied assets, logos, exact layouts, dialogue, or character likeness.

## 2. Approved visual identity

### Central NOVA core

The defining element is a luminous, spherical energy orb.

- A bright cyan-white inner light with a soft atmospheric halo.
- Several fine concentric orbital rings, with different speeds and directions.
- Sparse particles and occasional scanning arcs to give depth and a sense of intelligence.
- Layered translucent geometry; avoid a flat circle, generic chatbot avatar, or overcomplicated reactor.
- The orb is the visual anchor, not a decoration competing with the task.

### Orb states and motion

The orb must communicate NOVA's current state at a glance:

| State | Visual behaviour |
|---|---|
| Idle | Slow, calm orbital movement; low-intensity breathing glow. |
| Listening | Rings become more responsive; subtle pulse follows detected speech. |
| Thinking | Inner light brightens; orbital elements accelerate in a controlled way. |
| Speaking | Smooth rhythmic light modulation, synchronized with speech where technically possible. |
| Working | A visible progress arc or orbit marker communicates task progress. |
| Waiting for approval | Distinct amber/gold accent appears temporarily; cyan remains the identity colour. |
| Error / offline | Motion settles; a clear status label explains the issue. |

Motion should be smooth and purposeful. Provide a reduced-motion option and avoid rapid flashing.

### Colour system

- Base background: near-black / deep midnight navy.
- Main accent: electric cyan / ice blue.
- Primary text: cool white.
- Secondary text: desaturated blue-grey.
- Borders and dividers: subtle blue-grey with low contrast.
- Status colours: green for healthy/complete, amber for approval or attention, red for errors only.

Cyan is the identity colour, not a reason to outline every component in neon. Use glow selectively around the orb, active controls, and important live states.

### Materials and typography

- Dark translucent glass-like panels with restrained blur where supported.
- Fine borders, layered surfaces, soft shadows and generous spacing.
- Modern, highly readable sans-serif for interface text.
- Monospaced typography for timestamps, telemetry, IDs, and technical status.
- Strong contrast and readable text sizes; no tiny decorative data.

## 3. Desktop and web command environment

### Overall composition

Use a spacious, responsive command-centre layout:

1. **Left navigation rail:** compact, persistent access to major areas.
2. **Central stage:** the NOVA orb and current conversation / task.
3. **Right intelligence panel:** contextual information that appears when useful.
4. **Bottom command dock:** text entry, attachments, and deliberate voice activation.
5. **Top status strip:** identity, cloud connection, and current system state.

The orb should be prominent on the home/idle state. During a long conversation or document task, it can become smaller or move into a compact presence indicator so content remains the priority.

### Navigation

Initial destinations:
- Home
- Conversations
- Projects
- Tasks
- Memory
- Connected apps
- Settings

The rail can collapse to icons. Active navigation uses a restrained cyan marker, not a large glowing button.

### Central stage

The home state should feel like entering NOVA's environment:
- Large central orb with its current state.
- A concise greeting or status line.
- A clear command prompt such as “What would you like me to do?”
- Optional quick actions for common workflows, such as continue a project or review active tasks.

When a conversation is active:
- Keep messages readable and uncluttered.
- Show tool activity as a compact, expandable activity timeline.
- Present plans and results clearly.
- Preserve the orb as a smaller live presence, rather than forcing every message around a giant animation.

### Right intelligence panel

Context-aware and collapsible. It can show:
- Current task plan and progress.
- Files and sources being used.
- Relevant project context.
- Connected tools involved.
- Approval requests and permission details.

It should remain hidden or minimal when there is nothing useful to show. It must not become a wall of fake telemetry.

### Bottom command dock

- Wide, elegant input field with clear focus state.
- Text entry and attachment controls.
- Prominent but deliberate microphone control.
- Send / stop control appropriate to the current state.
- Voice listening state always visible; never imply that the microphone is active when it is not.

## 4. Mobile layout

Adapt the design rather than shrinking the desktop screen:
- The orb becomes a compact header presence or a focused voice screen.
- Conversation and task content use the full available width.
- Bottom navigation: Home, Chats, Tasks, Settings.
- Voice control is prominent but requires deliberate activation.
- Project details, memory, and connected apps open as dedicated screens or sheets.
- Approval requests receive a clear, focused screen with action details.

## 5. Voice experience

- Natural, mature, composed British male voice.
- Text and voice share the same conversation and task state.
- Wake phrase: “Nova”.
- Prefer local/on-device wake-word detection where practical.
- Do not stream ambient audio by default. Send audio only after wake detection or explicit push-to-talk.
- Persistent, obvious listening indicator and immediate pause/disable control.
- Voice responses should be interruptible; NOVA should support follow-up questions without restarting context.

## 6. Capability model

NOVA's intelligence should be separated from its tools:
1. **Reasoning and planning:** understand goals, break them into steps, decide when tools are needed.
2. **Knowledge and retrieval:** answer from model knowledge and permitted sources, with uncertainty made clear.
3. **Tools and integrations:** use connected apps and services through explicit, scoped connectors.
4. **Computer and device actions:** only through supported, permissioned interfaces.
5. **Memory and personalization:** retain useful user-approved context with controls.
6. **Local compute:** optional, user-controlled use of the user's own PC for workloads that benefit from it.

A task should be marked complete only after the relevant tool confirms success.

## 7. Permission tiers

- **Routine:** read-only lookups and low-risk organization within granted access.
- **Confirm first:** sending messages, publishing, purchases, sharing, deleting, or changing important settings.
- **Restricted:** actions not supported, not authorized, or unsafe. Explain the limitation and offer a safe alternative where possible.

Permissions should be visible, revocable, and scoped by app/action. NOVA must not request broad access when a narrower permission will do.

## 8. Cross-device identity

The same account should identify the user across web, desktop, and mobile. Conversations and permitted memory sync through the cloud. Devices should show active sessions and allow the user to revoke them.

## 9. Implementation principles

- Build the first interface as a responsive web app; reuse its design system for desktop and mobile clients later.
- Create the orb as a reusable component driven by explicit application states, not by arbitrary animation alone.
- Keep animation lightweight, with a static/reduced-motion fallback.
- Do not fabricate live system metrics. Every displayed status must come from a real backend or be clearly labelled as illustrative during prototyping.
- Keep accessibility, keyboard navigation, contrast, and responsive behaviour in scope from the first implementation.
- Keep the interface functional without voice or animation support.

## 10. Decisions still open

- Whether the first screen should be a dedicated orb-first command home or open directly into the last conversation.
- Exact orb scale and whether it remains visible during long tasks.
- Which quick actions belong on the home screen.
- Final navigation labels and first-release scope.
