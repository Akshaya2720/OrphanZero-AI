import os, json, secrets, hashlib, hmac, time, re, io
from pathlib import Path
from threading import Lock
import jwt, httpx
from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Request,
    Response,
    Form,
    UploadFile,
    BackgroundTasks,
)
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from typing import Literal
import engine, imaging

root = Path(__file__).parent
store = Path(os.getenv("OZ_DATA", "local"))
store.mkdir(exist_ok=True)
key = store / "secret"
if not key.exists():
    key.write_text(secrets.token_hex(32))
secret = os.getenv("OZ_SECRET") or key.read_text()
if len(secret) < 32:
    raise RuntimeError("Use a secret of at least 32 characters.")
db = create_engine("sqlite:///" + str(store / "archive.db"))


@event.listens_for(db, "connect")
def connect(conn, _):
    conn.execute("PRAGMA foreign_keys=ON")


with db.begin() as c:
    if c.exec_driver_sql("pragma user_version").scalar() == 0:
        c.connection.driver_connection.executescript(
            (root / "001.sql").read_text()
        )
app = FastAPI(title="OrphanZero • Research API", version="0.1")
admin = "Administrator"
rad = "Radiologist"
research = "Researcher"
lock = Lock()
jobs = {}


def query(sql, *args):
    with db.begin() as c:
        result = c.exec_driver_sql(sql, args)
        return (
            [dict(r) for r in result.mappings()]
            if result.returns_rows
            else result.lastrowid
        )


def log(u, s):
    query("insert into audit(author,event) values(?,?)", u["id"], s)


def require(ok, msg="Access denied", code=403):
    if not ok:
        raise HTTPException(code, msg)


def hashed(password, salt):
    return (
        salt
        + "."
        + hashlib.scrypt(
            password.encode(), salt=salt.encode(), n=2**15, r=8, p=3, maxmem=67108864
        ).hex()
    )


class Account(BaseModel):
    name: str = Field(pattern=r"^[a-zA-Z0-9_-]{3,35}$")
    password: str = Field(min_length=12, max_length=128)


@app.middleware("http")
async def protect(req: Request, call_next):
    if req.method not in ("GET", "HEAD") and req.headers.get("x-oz") != "1":
        return Response(status_code=403)
    res = await call_next(req)
    res.headers["Cache-Control"] = "no-store"
    res.headers["X-Frame-Options"] = "DENY"
    res.headers["X-Content-Type-Options"] = "nosniff"
    return res


@app.get("/api/setup")
def setup():
    return dict(
        empty=not query("select id from users limit 1"),
        institution=os.getenv("OZ_INSTITUTION", "Local research lab"),
    )


@app.post("/api/register")
def register(a: Account):
    with lock:
        role = admin if setup()["empty"] else "Pending"
        try:
            i = query(
                "insert into users(name,password,role) values(?,?,?)",
                a.name,
                hashed(a.password, secrets.token_hex(16)),
                role,
            )
        except IntegrityError:
            raise HTTPException(409, "Username taken.")
    log(dict(id=i), "Registered • " + role)
    return role


@app.post("/api/login")
def login(a: Account, res: Response):
    rows = query("select * from users where name=?", a.name)
    require(
        rows
        and hmac.compare_digest(
            rows[0]["password"], hashed(a.password, rows[0]["password"].split(".")[0])
        ),
        "Invalid login.",
        401,
    )
    u = rows[0]
    require(u["role"] != "Pending", "Awaiting administrator approval.")
    token = jwt.encode(
        dict(sub=str(u["id"]), v=u["version"], exp=int(time.time()) + 28800),
        secret,
        algorithm="HS256",
    )
    res.set_cookie(
        "oz",
        token,
        httponly=True,
        samesite="strict",
        secure=os.getenv("HTTPS") == "1",
        max_age=28800,
    )
    log(u, "Signed in")
    return u["role"]


def user(req: Request):
    try:
        t = jwt.decode(req.cookies.get("oz", ""), secret, algorithms=["HS256"])
        return query(
            "select id,name,role from users where id=? and version=? and role!='Pending'",
            t["sub"],
            t["v"],
        )[0]
    except (jwt.InvalidTokenError, IndexError, KeyError):
        raise HTTPException(401, "Sign in again.")


U = Depends(user)


@app.post("/api/logout")
def logout(res: Response, u=U):
    query("update users set version=version+1 where id=?", u["id"])
    res.delete_cookie("oz")


@app.get("/api/users")
def users(u=U):
    require(u["role"] == admin)
    return query("select id,name,role from users")


@app.put("/api/users/{i}")
def assign(
    i: int,
    role: Literal[
        "Pending", "Researcher", "Radiologist", "Pharmaceutical", "Administrator"
    ],
    u=U,
):
    require(u["role"] == admin and u["id"] != i)
    query("update users set role=?,version=version+1 where id=?", role, i)
    log(u, f"Updated account {i} to {role}")


def insert(row, source, category, c):
    def run(sql, *params):
        return c.exec_driver_sql(sql, params)

    p, s, t = row["patient"], row["study"], row["series"]
    run("insert or ignore into patients values(?,?,?)", p, source, category)
    run("insert or ignore into studies values(?,?)", s, p)
    run("insert or ignore into series values(?,?,?)", t, s, row["scanner"])
    require(
        run(
            "select 1 from patients join studies using(patient) join series using(study) where patient=? and study=? and series=? and category=? and scanner=?",
            p,
            s,
            t,
            category,
            row["scanner"],
        ).first(),
        "Inconsistent study, scanner or category.",
        409,
    )
    run(
        "insert into images(series,sop,idx,png,data,vector,model) values(?,?,?,?,?,?,?)",
        t,
        row["sop"],
        row["idx"],
        row["png"],
        row["data"],
        json.dumps(row["vector"]),
        engine.VERSION,
    )


@app.post("/api/demo")
def demo(u=U):
    require(u["role"] == admin)
    try:
        with db.begin() as c:
            for i in range(36):
                g = "ABC"[i // 12]
                p = f"SIM-{i+1:03}"
                s, t, v = [imaging.uid(secret, p + x) for x in "stv"]
                a = engine.phantom(g, i)
                png, vec = engine.features(a)
                insert(
                    dict(
                        patient=p,
                        study=s,
                        series=t,
                        sop=v,
                        idx=1,
                        scanner="Sim " + str(i % 2 + 1),
                        png=png,
                        vector=vec,
                        data=imaging.pack(a, p, s, t, v, 1),
                    ),
                    "Synthetic",
                    g,
                    c,
                )
    except IntegrityError:
        raise HTTPException(409, "Synthetic set already loaded.")
    log(u, "Indexed 36 synthetic phantoms")


def ingest(batch, category, j, u):
    try:
        rows = [imaging.read(raw, secret) for raw in batch]
        with db.begin() as c:
            for r in rows:
                insert(r, "Imported", category, c)
        jobs[j] = f"Indexed {len(rows)} images"
    except IntegrityError:
        jobs[j] = "Rejected batch • duplicate instance UID"
    except HTTPException as e:
        jobs[j] = e.detail
    except Exception as e:
        jobs[j] = "Rejected entire batch • " + (
            str(e)
            if type(e) == ValueError
            and str(e).startswith(
                ("Use ", "Burned", "Missing", "Expected", "Insufficient")
            )
            else "Check DICOM format and metadata"
        )
    log(u, jobs[j])


@app.post("/api/upload")
def upload(
    files: list[UploadFile],
    tasks: BackgroundTasks,
    approved: bool = Form(),
    category: str = Form("", pattern=r"^[A-Za-z0-9_-]{0,32}$"),
    u=U,
):
    require(
        u["role"] in (admin, rad) and approved, "Permission and pixel review required."
    )
    require(
        len(files) <= 100 and sum(f.size or 0 for f in files) <= 64000000,
        "Limit 100 files / 64 MB.",
        413,
    )
    j = secrets.token_hex(8)
    jobs[j] = "Processing"
    tasks.add_task(ingest, [f.file.read() for f in files], category, j, u)
    return j


@app.get("/api/jobs/{j}")
def job(j: str, u=U):
    return jobs.get(j, "Job unavailable")


joins = " from images m join series using(series) join studies using(study) join patients using(patient) "


def rows(source, v=False):
    result = query(
        """select m.id,patient,source,study,series,idx,scanner,category,model,
    coalesce((select status from reviews where image=m.id order by id desc limit 1),'Pending') status"""
        + (",vector" if v else "")
        + joins
        + "where source=? order by patient,study,series,idx,m.id",
        source,
    )
    if v:
        for r in result:
            r["vector"] = json.loads(r["vector"])
    return result


Source = Literal["Synthetic", "Imported"]


@app.get("/api/archive")
def archive(source: Source, u=U):
    data = rows(source)
    return dict(
        user=u,
        rows=data if u["role"] != "Pharmaceutical" else [],
        count=len(data),
        activity=(
            query("select event,created from audit order by id desc limit 10")
            if u["role"] == admin
            else query(
                "select event,created from audit where author=? order by id desc limit 10",
                u["id"],
            )
        ),
        runs=query(
            "select id,created from runs where json_extract(result,'$.source')=? order by id desc",
            source,
        ),
    )


def access(u):
    require(u["role"] in (admin, rad, research))


def image(i):
    r = query("select * from images where id=?", i)
    require(r, "Image unavailable", 404)
    return r[0]


@app.get("/api/image/{i}")
def get_image(i: int, dicom: bool = False, u=U):
    access(u)
    r = image(i)
    log(u, ("Exported" if dicom else "Viewed") + f" image {i}")
    return Response(
        r["data"] if dicom else r["png"],
        media_type="application/dicom" if dicom else "image/png",
        headers=(
            {"Content-Disposition": f"attachment; filename=research-{i}.dcm"}
            if dicom
            else {}
        ),
    )


@app.delete("/api/source/{source}")
def clear(source: Source, u=U):
    require(u["role"] == admin)
    with db.begin() as c:
        c.exec_driver_sql("delete from patients where source=?", (source,))
        c.exec_driver_sql(
            "delete from runs where json_extract(result,'$.source')=?", (source,)
        )
    log(u, "Deleted local dataset • " + source)


class Review(BaseModel):
    status: Literal["Accept", "Reject", "Further review"]
    note: str = Field(max_length=600)


@app.post("/api/reviews/{i}")
def review(i: int, r: Review, u=U):
    require(u["role"] in (admin, rad))
    image(i)
    query(
        "insert into reviews(image,author,status,note) values(?,?,?,?)",
        i,
        u["id"],
        r.status,
        r.note,
    )
    log(u, f"Reviewed image {i} • " + r.status)


@app.get("/api/reviews/{i}")
def reviews(i: int, u=U):
    access(u)
    return query(
        "select note,status,created from reviews where image=? order by id desc", i
    )


@app.get("/api/map")
def analyse(source: Source, selected: int = 0, u=U):
    access(u)
    data = rows(source, True)
    require(
        not selected or any(r["id"] == selected for r in data), "Unknown study", 404
    )
    try:
        return engine.explore(data, selected)
    except ValueError as e:
        raise HTTPException(422, str(e))


@app.post("/api/run")
def run(source: Source, hidden: str, u=U):
    require(u["role"] in (admin, research))
    try:
        out = engine.experiment(rows(source, True), hidden)
    except ValueError as e:
        raise HTTPException(422, str(e))
    out["source"] = source
    i = query("insert into runs(author,result) values(?,?)", u["id"], json.dumps(out))
    log(u, f"Completed blind evaluation {i}")
    return out


@app.get("/api/run/{i}")
def past(i: int, u=U):
    access(u)
    r = query("select result from runs where id=?", i)
    require(r, "Run unavailable", 404)
    return json.loads(r[0]["result"])


def pacs(method, path, data=None):
    url = os.getenv("ORTHANC_URL")
    require(url, "Orthanc unavailable • configure ORTHANC_URL.", 503)
    try:
        res = httpx.request(
            method,
            url.rstrip("/") + path,
            auth=(os.getenv("ORTHANC_USER", ""), os.getenv("ORTHANC_PASSWORD", "")),
            content=data,
            headers={"Content-Type": "application/dicom"} if data else {},
            trust_env=False,
            timeout=10,
        )
        res.raise_for_status()
        return res
    except httpx.HTTPError:
        raise HTTPException(
            502, "Orthanc unavailable. Check connection and credentials."
        )


@app.get("/api/pacs")
def health(u=U):
    require(u["role"] == admin)
    return pacs("GET", "/system").json()["Version"]


@app.post("/api/pacs/{i}")
def push(i: int, u=U):
    require(u["role"] == admin)
    r = image(i)
    receipt = pacs("POST", "/instances", r["data"]).json()
    back = pacs("GET", "/instances/" + receipt["ID"] + "/file").content
    require(
        imaging.dicom.dcmread(io.BytesIO(back)).SOPInstanceUID == r["sop"],
        "PACS verification failed",
        502,
    )
    log(u, f"Verified Orthanc instance {i}")
    return "Orthanc round trip verified"


@app.get("/api/window/{i}")
def window(i: int, width: float, level: float, u=U):
    access(u)
    require(0.05 <= width <= 4 and -0.5 <= level <= 1.5, "Invalid display range", 422)
    import numpy as np
    from PIL import Image

    a = imaging.dicom.dcmread(io.BytesIO(image(i)["data"])).pixel_array.astype(float)
    low, high = np.percentile(a, [1, 99.8])
    pixels = np.clip(((a - low) / (high - low) - level) / width + 0.5, 0, 1)
    buf = io.BytesIO()
    Image.fromarray(np.uint8(pixels * 255)).save(buf, format="PNG")
    return Response(buf.getvalue(), media_type="image/png")


if (root / "dist/index.html").exists():
    app.mount("/", StaticFiles(directory=root / "dist", html=True))
else:
    @app.get("/", include_in_schema=False)
    def bundled_interface():
        return Response((root / "Workspace.html").read_bytes(), media_type="text/html")
