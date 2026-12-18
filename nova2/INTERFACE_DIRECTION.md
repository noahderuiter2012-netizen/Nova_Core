# NOVA 2.0 — Interface Direction

**Status:** Proposed direction; final visual design awaits Noah's approval.  
**Product principle:** One intelligent assistant, one consistent identity, available across web, desktop, and mobile.

## 1. Experience goal

NOVA should feel like a capable, general-purpose personal AI system rather than a conventional chatbot. The user describes an outcome in natural language; NOVA reasons about the task, selects available tools, performs permitted steps, and reports the result.

The ambition is broad capability, not a false promise of omnipotence. NOVA must clearly communicate when it lacks access, information, or a required capability. Tool access is modular and permission-controlled.

## 2. Recommended visual direction

A professional, restrained command-centre interface:
- Deep charcoal / near-black foundation with a soft neutral surface hierarchy.
- One restrained accent colour, with a second status colour used only for system states.
- Crisp typography, generous spacing, clear hierarchy, subtle motion.
- No constant holograms, excessive glowing borders, or decorative sci-fi clutter.
- A distinctive NOVA symbol and visual language, original rather than copying JARVIS or Marvel assets.

The interface should feel premium, calm, intelligent, and readable for long work sessions.

## 3. Core desktop and web layout

### Navigation rail
- Home
- Conversations
- Projects
- Tasks
- Memory
- Connected apps
- Settings

The rail can collapse to icons. Project and task areas should become useful workspaces, not just chat-history folders.

### Main workspace
- A welcoming home state with a clear prompt: “What would you like me to do?”
- Conversation view with readable message hierarchy, tool activity, progress, and results.
- Composer supporting text, attachments, and voice input.
- Long-running tasks remain visible and can be reopened.

### Context panel
An optional right-hand panel that appears when useful:
- Current task plan and progress
- Files or sources being used
- Relevant project context
- Connected tools involved
- Approval requests

It should not occupy space when it has nothing useful to show.

### System status
A compact status area for connection, voice state, active task, and account identity. Listening must never be ambiguous: show a clear microphone/listening indicator and an obvious pause/disable control.

## 4. Mobile layout

Use the same design language, adapted rather than squeezed:
- Conversation as the primary screen.
- Bottom navigation for Home, Chats, Tasks, and Settings.
- A prominent voice control that is easy to activate intentionally.
- Task progress and approvals presented as focused cards or screens.
- Project/context details open as dedicated views or sheets.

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

## 9. Interface decisions still open

Before detailed UI implementation, confirm:
- Overall visual theme and accent colour.
- Whether the home screen opens directly into chat or into a dashboard with recent tasks.
- How prominent the voice control should be.
- Which navigation destinations belong in the first release.

## 10. Recommended first-release decision

Start with a responsive web app using the desktop layout above. Keep the conversation as the centre of the experience, with optional task/context panels. Reuse the same design system for desktop and mobile clients later. This gives NOVA a coherent identity without delaying the core assistant behind three separate interface builds.
