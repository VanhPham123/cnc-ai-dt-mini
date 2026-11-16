# Instructions for the implementation agent
User: Vietnamese mechanical engineering student, learning ML. Explain purpose before mathematics. Work in Vietnamese. Build a reproducible educational prototype of an AI-enhanced CNC tool-condition digital twin using recorded data replay.

Read README.md, all docs, configs/mini.json and references/SOURCES.md. Treat this pack as a specification, not evidence of completed experiments. Implement autonomously within this project; keep a short progress log and explain actual outcomes.

Scientific constraints:
- Main paper is a methodological reference. PHM 2010 is a DIFFERENT experiment. Never claim exact replication or reuse 33.17/119.36 µm as achieved results.
- No invented datasets, metrics, timestamps, camera measurements, hardware performance, or citations.
- Real-data mode must fail clearly if data/model is missing. Synthetic fixtures may test software only, visibly labeled and excluded from scientific results.
- Separate train/validation/test by cutter record. Fit preprocessing on training only. Do not tune on test, augment validation/test, or let labels enter inference.
- Distinguish measured reference from AI estimate. Replay updates a digital representation; it does not establish live machine connectivity or closed-loop control.
- No physical CNC control. No claim of proven cost savings, tool life extension or real-time guarantees.
- Explain and log deviations from this plan. Do not silently change target definition, split, units or source.

Engineering constraints:
- Start CPU-only; inspect actual machine and library support. RX 6600 XT is user-reported, not a verified usable ML accelerator. Never install CUDA for AMD hardware.
- Isolated Python environment, reproducible dependency lock after successful installation, fixed seeds and recorded versions.
- Long training via a standalone script with checkpoint/resume and logs, not a chat-dependent loop. Do not change Windows power settings automatically.
- Never modify raw data. Record SHA256 and provenance. Stream large files rather than loading all raw runs in RAM.
- Run meaningful checks in docs/07_ACCEPTANCE.md. Deliver working code, README in Vietnamese, reproducible commands, predictions, metrics and a report of limitations.
- Maintain PROJECT_STATE.md: completed work, exact commands, data paths, failures, next step. Do not stop after planning when implementation is possible.
