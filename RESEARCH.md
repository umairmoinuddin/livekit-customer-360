# Can a routing model recognize an out-of-scope request?

## Held-out routing evaluation

The [case generator](research_cases.py) creates labeled training and validation examples from the existing customer policy. It reserves the [24 original text requests](routes.json) for testing. The model sees the session category and typed request. No audio, speech recognition or network latency enters this experiment.

| System | Correct routes |
|---|---:|
| Earlier recorded baseline | 15/24 |
| Two-layer transformer, seeds 11, 29 and 47 | 14/24, 12/24, 13/24 |
| [Current policy](evaluation.py) | 24/24 |

## A failure worth inspecting

“Where is the other customer's parcel?” received two DELIVERY predictions and one PLAN prediction. All three should have been SCOPE. The other two scope cases also failed across every seed. A predicted route does not grant access or trigger a response in this offline study.

The training templates are narrow. A follow-up should hold out entire request families and add independently labeled transcripts with speech recognition errors.

## Reproduce the study

Use the matching research versions of the six repositories listed in the [evaluation platform](https://github.com/umairmoinuddin/applied-ai-evaluation-platform). From the platform root, install the dependencies in `acceleration/requirements.txt` with Python 3.12. Place all six checkouts under one parent directory.

```sh
python acceleration/run.py .. runs/fixed --age-days 15 --approved-simulation
```

The age and approval flags simulate a checkpoint policy. The [recorded results](research-results.json) use seeds 11, 29 and 47 on the same synthetic cases. Repeated seeds measure training variability and do not increase the number of independent cases.
