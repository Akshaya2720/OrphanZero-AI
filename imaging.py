import hashlib, hmac, io, uuid, re
import pydicom as dicom
from pydicom.uid import ExplicitVRLittleEndian, MRImageStorage, UID
from pydicom.dataset import FileMetaDataset, FileDataset
import numpy as np
from engine import features


def digest(secret, value):
    return hmac.new(secret.encode(), str(value).encode(), hashlib.sha256).hexdigest()


def uid(secret, value):
    return "2.25." + str(int(digest(secret, value)[:32], 16))


def pack(a, patient, study, series, sop, index):
    meta = FileMetaDataset()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    meta.MediaStorageSOPClassUID = MRImageStorage
    meta.MediaStorageSOPInstanceUID = sop
    d = FileDataset(None, {}, file_meta=meta, preamble=bytes(128))
    d.SOPClassUID = MRImageStorage
    d.SOPInstanceUID = sop
    d.Modality = "MR"
    d.PatientID = d.PatientName = patient
    d.PatientIdentityRemoved = "YES"
    d.DeidentificationMethod = "Research derivative, allowlisted fields"
    d.StudyInstanceUID = study
    d.SeriesInstanceUID = series
    d.InstanceNumber = index
    d.SeriesNumber = 1
    d.Rows, d.Columns = a.shape
    d.SamplesPerPixel = 1
    d.PhotometricInterpretation = "MONOCHROME2"
    d.BitsAllocated = d.BitsStored = 16
    d.HighBit = 15
    d.PixelRepresentation = int(a.dtype.kind == "i")
    d.PixelData = a.astype("<i2" if d.PixelRepresentation else "<u2").tobytes()
    b = io.BytesIO()
    dicom.dcmwrite(b, d, enforce_file_format=True)
    return b.getvalue()


def read(raw, key):
    d = dicom.dcmread(io.BytesIO(raw))
    if (
        d.Modality != "MR"
        or d.SOPClassUID != MRImageStorage
        or d.file_meta.TransferSyntaxUID.is_compressed
        or int(d.get("NumberOfFrames", 1)) != 1
        or d.PhotometricInterpretation != "MONOCHROME2"
        or d.SamplesPerPixel != 1
        or d.BitsAllocated not in [8, 16]
        or d.Rows * d.Columns > 4194304
    ):
        raise ValueError("Use uncompressed single-frame monochrome brain MR DICOM.")
    if d.get("BurnedInAnnotation", "").strip().upper() not in ["NO", ""]:
        raise ValueError("Burned-in annotation risk. Import blocked.")
    ids = [d.StudyInstanceUID, d.SeriesInstanceUID, d.SOPInstanceUID]
    if not d.PatientID.strip() or not all(UID(i).is_valid for i in ids):
        raise ValueError("Missing subject or invalid UID.")
    p = "R-" + digest(key, d.PatientID.strip())[:14]
    study, series, sop = [uid(key, i) for i in ids]
    i = int(d.get("InstanceNumber") or 0)
    a = d.pixel_array
    png, v = features(a)
    return dict(
        patient=p,
        study=study,
        series=series,
        sop=sop,
        idx=i,
        scanner=(
            "Device "
            + digest(
                key,
                str(d.get("Manufacturer", ""))
                + str(d.get("ManufacturerModelName", "")),
            )[:6]
            if d.get("Manufacturer")
            else "Unknown"
        ),
        png=png,
        vector=v,
        data=pack(a, p, study, series, sop, i),
    )
