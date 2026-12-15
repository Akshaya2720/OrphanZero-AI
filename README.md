# OrphanZero AI

**Discover what medicine has missed.**

Explore brain MR image similarity, anomaly scores and patient clusters with a reproducible held-out category experiment.

## Quick preview

Download [Preview.html](Preview.html) and open it in a browser. Select **Launch workspace**. It includes 36 synthetic images and precomputed results. The preview source is in [preview-source.zip](preview-source.zip).

## Full application

Phase 1 local research demonstrator for brain MR. Begin with synthetic data. No medical validation, clinical approval or regulatory certification. No medical decisions. Never upload identifiable or clinical production data.

## Start on Windows
Extract the ZIP into a writable folder. Open PowerShell in the folder containing app.py. The included Workspace.html file is the compiled interface. Only an existing 64-bit Python (3.10 or newer, subject to wheel availability) and internet for pip are needed. The scripts do not install Python, change security policy or require admin privileges.

```powershell
python -V
.\setup.ps1
.\start.ps1
```

Open http://127.0.0.1:8000 and click Launch workspace. Stop with Ctrl+C. Subsequent launches only require start.ps1. Keep the first launch private on loopback. First registration becomes administrator. Subsequent users are Pending until the administrator changes their role in Administration. One lab per installation, with a shared archive. Administrators can approve users, import, review, run experiments, export, purge and send to Orthanc. Radiologists can import, review and export. Researchers can inspect, export and run experiments. Pharmaceutical accounts have aggregate image counts only. Logout invalidates all sessions for that user. Tokens expire after eight hours.

If script execution is restricted, use the equivalent commands individually in PowerShell. Stop at any failure.

```powershell
python -c "import sys; print(sys.executable,sys.version); assert sys.version_info >= (3,10) and sys.maxsize > 2**32"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: --dry-run -r requirements.txt
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

## Three-minute demonstration
1. In Overview choose Load synthetic set. This explicitly generates 36 phantoms in three groups. Counts reflect records in SQLite. The public brain is a conceptual Three.js model.
2. Open Image archive. Search SIM-025. Select it, zoom, drag, adjust relative window width and level, then compare another subject. Save a non-identifying review. Accept and Reject record reviewer judgement only.
3. Open ZeroLabel for a distance flag and PhenoTwin for ranked neighbours. In Discovery lab rotate the map, select a dot, inspect group membership and check scanner mix. A candidate group can be a technical artifact.
4. Open Blind experiment. Withhold C and run. Check that C has zero training subjects. Review the scores and export the JSON. This measures separation of synthetic pattern types only. No metrics exist before running. Saved runs persist on restart.
5. Administration shows the latest ten audit events, account controls and dataset deletion. Deletion cascades through local data and runs for the selected source. It retains account and audit history. It cannot erase independent exports, backups or Orthanc copies. Avoid concurrent imports while deleting.

## Dataset preparation
Use a permissioned, already de-identified, defaced public research set that permits local processing. Retain licence and consent records outside this prototype. Prefer one matched slice per participant with identical plane, pixel spacing, matrix, sequence and acquisition conditions. Curate these upstream. Do not mix sites or subject namespaces. Verify one stable unique PatientID per person across all visits. Duplicate people under different IDs will leak between partitions.

- Use Part 10, conventional MR Image Storage, uncompressed single-frame MONOCHROME2, 8 or 16 bits, at least 32 pixels per dimension, maximum 4,194,304 pixels. Include valid study, series and instance UIDs. No compressed, enhanced multiframe or NIfTI inputs.
- Check every pixel for faces, overlays and identifying text before upload. Explicit burned-in flags are blocked. Missing or incorrect tags can pass. There is no OCR or defacing. Only research derivatives are retained. Original geometry, calibration, private tags and most metadata are discarded. The derivative is unsuitable for diagnostic interchange.
- In Image archive expand Import DICOM. Use files or folder, excluding unrelated files. Limit each batch to 100 files and 64 MB. Use a single non-identifying category code per batch, consistent across the patient's scans. Leave blank only for exploratory work. Import rejects conflicting labels or duplicate instances atomically. Imports appear under Imported, separate from generated data. A wrong label requires clearing and rebuilding that dataset. Restrict to small cohorts.
- For a blind run include at least three labelled categories of six or more distinct subjects each. Do not change parameters after examining test results. See METHODOLOGY.md.

## Optional research PACS
Local mode works without Orthanc. To connect an isolated, disposable Orthanc server with HTTP authentication, set variables in the same PowerShell session before starting. Avoid plain HTTP outside loopback.

```powershell
$env:ORTHANC_URL = 'http://127.0.0.1:8042'
$env:ORTHANC_USER = 'research'
$env:ORTHANC_PASSWORD = (Get-Credential -UserName research -Message 'Research Orthanc').GetNetworkCredential().Password
.\start.ps1
```

Check Orthanc under Administration. In Image archive expand Series metadata & export and send one selected derivative. The API posts it to /instances, downloads the instance from /instances/{id}/file and compares SOP Instance UIDs. No remote browsing or background ingestion. The optional command below writes one synthetic instance to the configured test server.

```powershell
.\.venv\Scripts\python.exe check_orthanc.py
```

Optional Compose deployment from the extracted folder uses a separate database volume and internal Orthanc service. Only the app binds to host loopback. Run once to generate a private password in a new .env. Never commit this file. Do not regenerate it on every start.

```powershell
if (!(Test-Path .env)) { "ORTHANC_PASSWORD=$(python -c 'import secrets;print(secrets.token_hex(32))')" | Set-Content -Encoding ascii .env }
docker compose up --build
```

Stop with docker compose down. Docker is optional and the Compose recipe is unverified. Pin a reviewed Orthanc image digest before relying on reproducibility.

## Development
From this folder on Linux, using an existing compatible Python:

```bash
python -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

For UI changes use Node 22+ with npm. Run npm ci then npm run build. The API serves dist at the same origin. Optional browser regression uses Python Playwright and Chromium. Run against a fresh temporary OZ_DATA directory on port 8112 without ORTHANC_URL. Start the API on that port, set CHROMIUM to the browser executable and run python smoke.py in a second terminal. This creates a disposable random administrator.

## Troubleshooting
- Wheel resolution failure means one dependency does not have a compatible binary on your configured index. Read the first unavailable package. Check python -V and python -m pip --version. Use an existing compatible interpreter approved for the machine. No automatic fallback.
- If Smart App Control blocks python.exe, a DLL or a compiled extension, stop and request an approved environment. Do not disable security controls. A blocked venv may be incomplete. Docker Desktop pipe errors do not affect native launch.
- If port 8000 is occupied, change --port to 8001 and open the matching address. Run from the same folder each time. An empty archive after restarting often means a different working directory or OZ_DATA path.
- Forgot a password: stop the app, then run .\.venv\Scripts\python.exe reset_password.py from the same private deployment folder. The local operator needs filesystem access. No email recovery.
- Offline PACS: verify URL, credentials and the process. No fallback success is generated. Import errors reject the whole batch. Check the format, duplicates and labels. In-memory job IDs expire on restart.
- The generated local/secret and archive.db must remain together and private. Changing the secret changes pseudonyms. The database is unencrypted. Use an access-controlled workstation and encrypted disk. Keep backups under the same restrictions.

See ARCHITECTURE.md for interfaces and remaining work. See VALIDATION.md for tested scope.
