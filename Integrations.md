# Local integration boundaries

Use synthetic examples and leave external credentials unset. The public-facing demonstration is a screen recording of local software. No Meta account, live delivery, external calendar or hosted observability service was verified.

## Messaging

The dashboard and CLI only log messages in SQLite. Signed webhook parsing supports Instagram-style DMs and WhatsApp-style text. The test suite supplies dummy environment values, checks HMAC signatures, rejects unrelated accounts and echoes, and replaces the HTTP transport with mocks. Provider request shapes and unknown delivery outcomes are covered by tests. The server rejects outbound Meta mode and the transport blocks network requests to the two messaging hosts. No real meeting token, video link, email or calendar event is generated.

## Tracing

The local Trace tab needs no keys. The optional Langfuse exporter uses LANGFUSE_HOST, LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY and emits action names and span durations. Keep both keys unset in the local demo. Tests intercept its HTTP request and check that a timeout leaves the CRM transaction intact. Phase 2 disables the exporter explicitly.

## Operational limits

The private loopback dashboard has no account authentication. Do not expose it to the internet. A real deployment would need access controls, sender verification, consent and channel rules, encrypted storage, retention limits, provider reconciliation and a calendar with authoritative time slots. The static mock inventory is deliberately isolated from those systems.
