# Release checklist for a private demo

1. Use one private room per session, a dedicated test project, short-lived participant tokens and explicit dispatch. Keep secrets out of images. Set operator spending limits before using inference.
2. Run the offline suite, then build with `docker build -t customer360:review .`. Review dependency advisories and pin a reviewed base image digest for your platform. The runtime needs outbound connectivity to LiveKit.
3. In a staging room, test interruption, silence, model unavailability, repeated questions and a lost connection. Inspect speech timing, transcript accuracy and response correctness independently. Do not record sensitive speech. Check SDK logs as well as application logs.
4. Stop dispatch on any cross-account response, stale disclosure or unexpected action. Drain sessions, restore the last reviewed artifact and repeat the failing scenario before reopening.
5. A real deployment needs verified participant-to-account binding per call, server-side consent and freshness checks on every turn, restricted database access, audited transfer tools, multilingual evaluation, load tests, abuse limits, retention controls and human review. The fixture and keyword rules cannot provide those guarantees.
