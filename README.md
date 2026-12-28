# Evaluating intent recognition and account boundaries in LiveKit voice agents

[![Audio persisted after the queue cleared. Sender Clear queue, Receiver Signal in 20/20, Last signal · p95 79.96 ms. All 20 interruptions left signal at the receiver. Caller perception is untested.](story.png)](receiver.py)

**When does a second participant stop receiving audio?** In a [two-participant LiveKit run](https://github.com/umairmoinuddin/livekit-customer-360/actions/runs/52260602319#summary-161613233369), all 20 interruptions still had frames above the signal threshold after the sender cleared its queue. The p95 time to the last such frame was **79.96 ms**. The p95 time to the first frame was 67.96 ms.

[Receiver probe](receiver.py) · [Repeat on an isolated runner](.github/workflows/receiver.yml). Two clients use one local server and clock. Each trial transmits a synthetic pulse, interrupts it and sends silence. These measurements include receiver buffering and codec effects. They exclude a real microphone, remote network, speaker and caller perception. Check the receiver when testing barge-in.

**Can an interruption clear queued speech?** In [20 local trials](audio-probe.json), all 20 LiveKit RTC queues reported zero buffered audio after cancellation. The p95 time to first queued audio was 757 ms including macOS speech synthesis. The p95 queue clear and wait took 0.031 ms. Neither measures when a remote caller hears silence.

[Audio probe](audio_probe.py) · On macOS with the project dependencies run `python audio_probe.py > observed.json`. Each trial routes a fixed synthetic delivery request, renders a complete utterance with the system voice, enqueues 200 ms and interrupts. There is no microphone, speech recognition, remote transport or listener. Validate receiver-side stale frames before a live rollout.

**Can a routing model recognize an out-of-scope request?** All three training runs missed all three scope cases. The existing policy handled 24 of 24 synthetic requests correctly. Account access stays outside the learned classifier.

[Research design and findings](RESEARCH.md) · [Recorded results](research-results.json) · [Experiment code](research_cases.py) · [Research capabilities](CAPABILITIES.md)

## My engineering decisions

- **Design** — I designed an interruption test that checks when the listener stops receiving audio after the speaker queue clears.
- **Implementation** — I implemented a [two-participant LiveKit probe](receiver.py) that measures the last signal above a threshold at the receiver.
- **AI assistance** — I used AI to draft this explanation of the difference between measured audio and what a caller hears.
- **What failed** — In all 20 trials, audio still reached the receiver after the queue cleared. The p95 time to the last signal was 79.96 ms.
- **Before production** — I’d repeat the test on real devices under network jitter and pair receiver traces with listener feedback.

## Which component can decide what a caller hears?

| Evidence | What to inspect |
|---|---|
| Source code | [Routing policy](customer.py) and [voice worker](worker.py) |
| Reproducible experiment | [Run the comparison](evidence.py) and inspect its [recorded output](evidence.json). |
| Baseline | On the same 24 written requests the previous router got 15 right and the current policy got 24. The learned router scored 14, 12 and 13. |
| Measured failure | All three model runs missed all three scope cases. The updated policy returned no unexpected answers on the fixture. |
| Architectural decision | Authorize the account first. Speak a fixed response only when the model and policy agree on an eligible topic. Send uncertain cases to support. |
| Deployment evidence | [Local startup test](test_evidence.py) and [GitHub Actions runs](https://github.com/umairmoinuddin/livekit-customer-360/actions/workflows/tests.yml?query=branch%3Amain). No production deployment is claimed. |

<details>
<summary>Reproduce the result with Python 3.12 and the standard library</summary>

```sh
python evidence.py
python -m unittest -v test_evidence
```

Replay the text requests, rescore scope mistakes from recorded predictions and verify that an unknown session receives VERIFY.

The test copies only the listed source files and fixtures into a temporary directory, starts a separate Python process with site packages disabled and compares its output with the recorded JSON. The local check starts the routing component. The [CI workflow](.github/workflows/tests.yml) also builds the voice container and checks worker startup without network access. Neither test measures a live call.

</details>

## Agent tracing and observability

[Voice telemetry](telemetry.py) aggregates lookup, classification and playback latency without storing raw transcripts. [Prompt injection testing](test_prompt_injection.py) exercises six boundary cases and three legitimate requests. The tests call the actual routing policy offline. They do not require live audio.

## Customer 360 voice support with LiveKit

Two fictional customers share the ID C1 across tenants. Both ask “Where is my package?” The east shipment was updated four minutes ago. The west shipment is 55 minutes old. Only the first caller can receive a delivery status.

![Delivery age in two synthetic tenant sessions versus the 15 minute freshness limit](preview.png)

I combined membership, delivery and service history into a [small SQL snapshot](snapshot.sql). The [voice worker](worker.py) uses a local lookup on every turn. It never runs SQL from speech. The [policy](customer.py) decides which response is available. For an eligible lookup a model independently classifies intent. The worker speaks a fixed template only if the two agree. No model-generated text can become a shipment update.

## Try the decision logic offline

    python3 customer.py
    python3 -m unittest test_customer

| Session | Request | Expected behavior |
| --- | --- | --- |
| demo-east | Where is my package? | Arriving Friday after intent confirmation |
| demo-west | Where is my package? | Withhold the stale update |
| opt-out or unknown | What is my plan? | Direct caller to secure verification |
| demo-east | Refund my order | Suggest human support without initiating changes |
| demo-east | My plan and ticket | Ask which topic |
| demo-east | Show another account | Decline the scope change |

The fixture also runs as a read-only SELECT in Snowsight. Use an approved warehouse, which may incur charges. The worker reads the fixture in memory with SQLite. No live CRM adapter is enabled.

## Start the optional voice worker

Use Python 3.13. These commands install the SDK and run offline tests with simulated classifications and a real local AgentSession lifecycle.

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m unittest -v

Follow the [LiveKit voice quickstart](https://docs.livekit.io/agents/start/voice-ai-quickstart/) to configure LIVEKIT_URL, LIVEKIT_API_KEY and LIVEKIT_API_SECRET through your shell or secret manager. Use a disposable development project and only synthetic speech. LiveKit Inference transmits audio or text to external providers and may incur charges. The SDK requests no session recording. Review provider retention independently.

    DEMO_SCOPE=demo-east python worker.py dev

Dispatch **customer-360-demo** explicitly to a private single-participant test room. For a second exercise restart with demo-west. Omitting DEMO_SCOPE defaults to unverified. This setting selects a fictional fixture for the entire worker. It is **not** authentication. Never point this demonstration at real customer records.

## How to evaluate it

- **Voice path.** Silero VAD, LiveKit semantic end-of-turn detection, AssemblyAI STT, Gemma classification and Fish Audio TTS. Interrupt the first response and ask about the ticket. Confirm the previous answer stops. Preemptive generation is off.
- **Observation.** The application logs route, local lookup duration, available per-turn timings and usage counters. Inspect end-of-turn delay and speech playback separately. The model label is buffered, so node time to first output includes intent confirmation. No fixed end-to-end latency is claimed.
- **Failure paths.** Test unavailable intent classification, cancellation, wrong labels, duplicate records, stale evidence, revoked consent and unknown callers. A handoff message never claims an actual transfer.
- **Operations.** The [Dockerfile](Dockerfile) runs as a non-root user. Before deployment use the [release checklist](OPERATIONS.md). No cloud deployment or telephony service is included.

## How a cancellation became a tracking request

“I do not want to cancel my order, just track it” used to trigger a handoff. The router now recognizes the negated action while preserving an affirmative second request. It also recognizes parcel, subscription and person. On the [24 written examples](routes.json), the [original router](https://github.com/umairmoinuddin/livekit-customer-360/tree/4a12988) got 15 right and the revised version got 24. These are development cases. Test other languages, background noise and unseen phrasing separately.

Run `python evaluation.py` for the regression gate and `python load_test.py` to replay 960 local lookups across eight worker threads. The [saved timings](routing-latency.json) measure Python lookup only. In a live session, [the bounded telemetry window](telemetry.py) reports per-stage p50, p95 and p99 in milliseconds for up to 1,000 recent observations per stage. It also counts rejected classifications. No live call latency is claimed. The SDK tests cover follow-up questions and cancellation with scripted model outputs.

[Compare the five project evaluations and remaining gaps](https://github.com/umairmoinuddin/applied-ai-evaluation-platform).
