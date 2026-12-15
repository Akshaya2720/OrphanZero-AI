# Local architecture

```mermaid
flowchart TD
  UI[React and Three.js] --> API[FastAPI and JWT]
  API --> DB[(SQLite via SQLAlchemy)]
  API --> Job[In-process import]
  Job --> D[pydicom validation and derivative]
  D --> Grid[Slice features]
  Grid --> DB
  DB --> ML[Patient means]
  ML --> Map[PCA and DBSCAN]
  ML --> Blind[Independent holdout]
  API --> PACS[Optional Orthanc REST]
```

```mermaid
erDiagram
  PATIENTS ||--o{ STUDIES : has
  STUDIES ||--o{ SERIES : has
  SERIES ||--o{ IMAGES : contains
  IMAGES ||--o{ REVIEWS : receives
  USERS ||--o{ REVIEWS : writes
  USERS ||--o{ RUNS : executes
  USERS ||--o{ AUDIT : generates
```

001.sql initializes new databases with PRAGMA user_version 1. Embeddings and model ID live with each image. Exploratory scores are recomputed. Runs store JSON snapshots. One institution per installation. Role checks are in the API. scrypt protects passwords. The HttpOnly SameSite cookie holds an eight-hour signed token. State-changing requests require X-OZ set to 1. Use HTTPS=1 only behind HTTPS for Secure cookies. No cross-origin frontend is configured.

## API
Interactive schema at http://127.0.0.1:8000/docs and machine schema at /openapi.json. The browser application handles cookies and headers. For API clients maintain a cookie jar and include X-OZ: 1 on all writes, including login. Swagger's default write requests lack this custom header. All paths below begin with /api.

| Method | Path | Purpose |
|---|---|---|
| GET | /setup | First-run state and lab name |
| POST | /register, /login | JSON name and password |
| POST | /logout | Revoke sessions |
| GET, PUT | /users, /users/{id}?role=Researcher | List accounts or change role |
| POST | /demo | Generate synthetic dataset once |
| POST | /upload | Multipart files, approved=true, optional category. Returns job ID |
| GET | /jobs/{id} | Processing state or result |
| GET | /archive?source=Synthetic | Records, activity and runs. Imported is the other source |
| GET | /image/{id}, /window/{id}?width=1&level=0.5 | Preview and windowing. Add dicom=true to image for derivative |
| GET, POST | /reviews/{id} | Read notes or submit status and note |
| GET | /map?source=Synthetic&selected=1 | Distances, flags, clusters and matches |
| POST | /run?source=Synthetic&hidden=C | Compute and persist experiment |
| GET | /run/{id} | Retrieve snapshot |
| GET, POST | /pacs, /pacs/{id} | Health and verified transfer |
| DELETE | /source/{source} | Purge a local dataset and associated runs |

## Limits and roadmap
- Finish Phase 1 before advancing. Add an evaluated medical encoder, orientation and spacing harmonisation, complete DICOMweb/OHIF access, NIfTI preservation, graphical annotations, cohort saving and richer filters. Validate with appropriately licensed matched MRI. Replace quadratic in-memory distance matrices and synchronous experiment requests before scaling.
- The single-process build has no task recovery, automatic retention schedule, encryption at rest, OCR, detailed consent ledger, multi-institution isolation, public service hardening or comprehensive audit coverage. Approval is an operator attestation. Manual deletion does not securely wipe storage. No DPDP compliance claim. Require independent ethics, privacy and security review before any sensitive use.
- Phase 2 would connect phenotype and rare disease sources, citations, evidence review and hypotheses. Phase 3 would add documented gene and compound relationships and monitoring. Phase 4 would evaluate longitudinal and federated approaches and external validation. These services are absent.
