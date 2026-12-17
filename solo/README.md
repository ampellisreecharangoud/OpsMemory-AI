# OpsMemory AI | Incident memory demo

Use Python 3.10+ with no third-party packages. Run these commands from the folder containing this README.

- Run tests with `python3 test_app.py`. Cloud calls are simulated in tests.
- Rehearse with `python3 app.py`. Offline matching requires two overlapping words and gives fixed prompts. It cannot demonstrate Hindsight.
- For the live demo, create a dedicated empty bank named opsmemory-staging-demo. Confirm your Hindsight Cloud API endpoint is https://api.hindsight.ai. Use a key with appropriate bank permissions. Cloud calls may consume credits. Start with `python3 app.py --cloud`. Paste the key into the hidden terminal prompt only.

## Record a demo

1. Choose 1. Read the baseline for a staging timeout under load.
2. Choose 2. Press Enter three times to select the latest incident and accept the synthetic cause and action. Type resolved then SAVE on separate lines. Confirm the retain succeeded in Hindsight.
3. Choose 0. Restart the same command with the same bank. Choose 3 for the second ticket. Cloud recall reads only from Hindsight. Look for references to connections left checked out. If evidence is empty, verify the bank and indexing before trying 3 again.
4. Choose 5 to open the generated HTML report. Refresh after updates. Compare the two tickets. A timeout on the first request may have a different cause. All AI advice requires verification.
5. Choose 4 for an unrelated synthetic example. Discuss whether the evidence is relevant. End with 0.

Use fictional data. History and reports are plaintext on this Mac. Offline and cloud records are separate. Do not publish generated files or secrets. A fresh cloud demo needs an empty bank. Restarting does not delete records. This is a single-user prototype with a terminal interface and a static HTML report.

## Interactive browser dashboard

From this folder, run `python3 dashboard.py --cloud` and enter your key privately. For a local rehearsal without cloud calls, run `python3 dashboard.py`. Keep this terminal open and visit http://127.0.0.1:8765/#review. Use New incident for synthetic descriptions and Record outcome only after checking the result. Each cloud analysis uses recall and reflect. Saving an outcome uses retain. Stop with Control+C before switching back to app.py. Avoid simultaneous writers. Use only on a trusted personal machine.

The interactive dashboard reads the matching JSON history on launch. It uses dashboard.bundle and has no Python dependencies outside the standard library. The HTML snapshot stays read-only. To update the cloud snapshot after a web session, run `python3 refresh.py`. Run `python3 -m unittest` for offline checks.
