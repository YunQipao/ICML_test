---
name: research-workflow
description: Run or resume the ICML project's bounded literature, idea, experiment, and independent review workflow from versioned research files.
---
# Research workflow

1. Read AGENTS.md, PROJECT_CONFIG and STATE.json. Reconcile queued or started tasks with retained run events and process ownership. Repair state by appending an audit decision. Do not rerun finished task IDs.
2. Keep each author's handoff separate until frozen. Record provenance and technical gaps in LITERATURE.md. Close all quick novelty checks before shortlisting and compare each shortlisted proposal to three verified primary sources.
3. Freeze hypothesis, data split, baselines, fairness constraints, budget and negative controls before execution. Put completion rules and hashes in the task manifest. Send that manifest to an independent reviewer.
4. Use research/run.py for approved tasks. Run locally with project venv when dependencies are needed. Save append-only raw outputs and separate reviewer reports. GPU requires the approved server environment and device preflight.
5. Record each decision and reason in REVIEW.md, link evidence in RESULTS.md, and update STATE.json and DASHBOARD.md. In the absence of GPU, execute review-approved CPU work and enforce the persisted resource wait deadline.
