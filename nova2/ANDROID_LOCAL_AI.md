# NOVA 2.0 — Android Local AI

## Decision

NOVA's first phone-first AI experiment will use Google's LiteRT-LM runtime as the model execution layer. The existing React web client and FastAPI backend remain separate from the on-device model until a tested bridge exists.

Google AI Edge Gallery is useful as a model and performance sandbox, but it is not currently a drop-in OpenAI-compatible inference server for NOVA. Its experimental MCP support makes the app an MCP client for connecting model-driven skills to an MCP server; it does not expose the Gallery's model as the `/v1/chat/completions` endpoint expected by NOVA's current backend.

## Verified integration options

### Option A — Web client with LiteRT-LM JavaScript

The official `@litert-lm/core` package can run supported `.litertlm` models in a browser. Its documented flow is:

1. Create an `Engine` from a model URL.
2. Create a conversation.
3. Send text and read the generated response.
4. Delete the engine when the session ends.

The official Web SDK currently documents text-in/text-out on WebGPU. It does not document multimodal attachments for the JavaScript SDK. This option is attractive because NOVA already has a React/Vite web client, but browser WebGPU availability and model compatibility must be checked on the actual phone before choosing it.

### Option B — Native Android client with LiteRT-LM Kotlin

The official Android SDK is `com.google.ai.edge.litertlm:litertlm-android`. It supports CPU, GPU and NPU backends, conversations, streaming, multimodal inputs, and tool use (when the selected model supports those capabilities).

The native client can own model loading and inference locally, then share only the user-approved conversation data with NOVA's account backend. This is the more robust long-term Android architecture, but it requires a small Kotlin Android application and a verified build.

## Device and model safeguards

- Do not assume that a phone's GPU or NPU is supported merely because the chip contains one. Start with the documented CPU backend for a first compatibility test; evaluate accelerators only after a successful baseline.
- Treat model size, context length, heat, memory pressure, and battery use as device-specific measurements. Never assume a model will run smoothly from its parameter count alone.
- Prefer a small, quantized text model for the first proof of concept. Do not download multi-gigabyte models until the runtime and available storage have been checked.
- Review each model's license and download conditions before use. Do not bypass gated model access.
- Keep inference local by default. No silent cloud fallback and no paid API keys.
- Show a clear local-model status and a visible indicator whenever a request leaves the device.
- Do not expose a local inference port to the public internet. Any future bridge must use authenticated, scoped requests and explicit user consent.

## First implementation sequence

1. Confirm the current phone/browser can use WebGPU, without downloading a model.
2. If supported, prototype the LiteRT-LM JavaScript adapter in a separate feature branch and run the frontend build.
3. If WebGPU is unavailable or unstable, build a native Kotlin client using LiteRT-LM and the CPU backend first.
4. Select a small model only after checking its license, exact file format, size, and runtime compatibility.
5. Connect the local client to NOVA's existing authenticated conversation API through a narrow, documented interface.
6. Add tests for offline behavior, model-unavailable errors, and ensuring no cloud request occurs in local-only mode.

## Current status

- [x] Confirmed Google AI Edge Gallery runs supported models on-device.
- [x] Confirmed Gallery's experimental MCP feature is not an OpenAI-compatible model API for the existing NOVA backend.
- [x] Confirmed official LiteRT-LM has JavaScript and Kotlin SDKs.
- [ ] Check WebGPU support on the target Android browser.
- [ ] Build and test a minimal local inference prototype.
- [ ] Integrate the prototype with NOVA's chat client.
