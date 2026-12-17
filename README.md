# OpsMemory AI

OpsMemory AI helps an engineer investigate recurring software incidents. The dashboard shows the current symptoms, related memories retrieved from Hindsight, and suggested checks. A person confirms the cause, action and outcome before the app stores the incident in the memory bank.

## Screenshots

**Landing page**

![OpsMemory AI landing page](docs/screenshots/landing.jpg)

**Incident review**

![Incident review with recalled evidence](docs/screenshots/incident-review.jpg)

**Incident analysis**

![Incident analysis and suggested engineering checks](docs/screenshots/incident-analysis.jpg)

## Run the dashboard

Use Python 3.10 or newer. The React dashboard is bundled, so you can run it without installing npm packages, FastAPI or a database.

From the repository root on macOS or Linux, run

```sh
cd solo
python3 dashboard.py --cloud
```

On Windows use `py -3 dashboard.py --cloud` from the same folder. Create a Hindsight Cloud memory bank with ID `opsmemory-staging-demo` and a key that can read and write that bank. The app uses `https://api.hindsight.ai`. Enter the key at the hidden terminal prompt. Cloud calls may use credits.

Keep the terminal open and visit [the local dashboard](http://127.0.0.1:8765/#review). Stop the server with Control+C.

For an offline rehearsal, run `python3 dashboard.py` without the cloud flag. Offline mode uses keyword matching and fixed prompts. It keeps a separate history and makes no Hindsight calls.

## Reproduce the memory test

Start with an empty demo bank and use synthetic data throughout.

1. Select **New incident**. Enter “Checkout in staging times out connecting to the database after sustained traffic.” Select **Analyse incident** and check the evidence count.
2. Select **Record outcome**. For this simulated case, enter “Failed requests left database connections checked out” as the cause and “Released connections in the error cleanup path. The repeat load test passed” as the verified action. Choose **Resolved**, confirm and save.
3. Restart the server in cloud mode with the same bank. Submit “Checkout in staging times out connecting to the database on the first request after deployment.”
4. Expand **Recalled evidence**. Check whether the original incident and its fix appear. Compare the triggers before applying the earlier diagnosis. A first-request failure warrants a check of connection initialization.
5. Try an unrelated symptom and inspect the relevance of any returned evidence.

In one synthetic run, the first ticket had zero recalled entries. The second showed five entries about that earlier incident. Multiple entries can refer to a single event. Counts and model responses vary.

## Implementation

| Component | Role |
| --- | --- |
| `solo/dashboard.py` | Local Python HTTP server, request validation and incident updates |
| `solo/app.py` | Hindsight recall, reflect and retain calls, plus the terminal demo |
| `solo/report.py` | Embeds saved incident data in a standalone dashboard |
| `frontend/main.tsx` | React ticket list, evidence, search and status filters |
| `frontend/incident-form.tsx` | New incident and outcome forms |
| `solo/dashboard.bundle` | Prebuilt frontend used by Python |
| `api/index.py` | Vercel API with allowlisted synthetic examples and offline matching |
| `vercel.json` | Vercel build, API routing and function configuration |

Hindsight recall supplies up to five displayed entries per analysis. Reflect generates investigation suggestions. Retain runs after a person confirms the outcome. Local JSON files preserve dashboard history. Cloud analysis retrieves evidence from the memory bank. The app does not execute fixes.

## Vercel deployment

See [Vercel deployment and environment setup](docs/VERCEL.md). The public Vercel demo uses only the two built-in synthetic scenarios, deterministic offline keyword matching, and PostgreSQL for shared demo history. It does not call Hindsight or accept arbitrary incident, cause, or fix text. The separate local `--cloud` workflow remains available.

## Tests and development

From `solo`, run `python3 -m unittest`. The tests use simulated cloud responses and local HTTP handler tests. Use the cloud walkthrough above to verify live integration.

To edit the frontend, see [frontend setup](frontend/README.md). After a cloud session, run `python3 refresh.py` from `solo` to rebuild the read-only HTML snapshot.

## Limitations and privacy

This is a single-user prototype for synthetic incidents on a trusted machine. Do not submit real production logs or credentials. Cloud mode sends ticket data to Hindsight. Local JSON history and HTML snapshots are plaintext and excluded from Git. A failed or partial outcome records the attempt. Open a new ticket for follow-up. AI suggestions may be incorrect even when retrieval succeeds.

## References and credits

- [Hindsight source](https://github.com/vectorize-io/hindsight) and [documentation](https://hindsight.vectorize.io/)
- [Vectorize introduction to agent memory](https://vectorize.io/what-is-agent-memory)
- Animated background adapted from the supplied shader by Matthias Hurrle (@atzedent).
