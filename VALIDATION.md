# Verification record
Linux, Python 3.12.16, Node 24.24.0. Synthetic inputs only.

- TypeScript and Vite build passed. One size warning for the main JS bundle including Three.js.
- Eight pytest tests passed. Coverage includes account approval, denied access, logout, role restrictions, feature validation, holdout isolation, deterministic replay, review storage, duplicate rejection, malformed uploads, burned-in flag blocking, dataset deletion, windowing, unavailable PACS and a simulated transfer. Two dependency warnings concerned Starlette TestClient and pytest plugin compatibility.
- Chromium browser smoke passed from new administrator through generated data, image display, comparisons, map and experiment, a mobile-width overflow check and the unavailable PACS state.
- Separate authenticated local Orthanc 1.12.7 REST transfer passed. One synthetic image was stored and fetched, and its SOP Instance UID matched. This test used a disposable local configuration with loopback-only access.
- Windows scripts, Python 3.14, Docker Compose, real hospital PACS and clinical datasets have not been tested. No model accuracy or clinical claims follow from software tests.
