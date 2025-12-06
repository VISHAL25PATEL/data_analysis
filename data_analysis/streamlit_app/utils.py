# streamlit_app/utils.py
from pathlib import Path
import json
from datetime import datetime
import uuid
import pandas as pd

ALLOWED_EXT = (".csv", ".xls", ".xlsx")

def ensure_dirs(data_dir: Path, report_dir: Path):
    data_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

def list_datasets(data_dir: Path):
    return sorted([p.name for p in data_dir.iterdir() if p.is_dir()])

def save_uploaded_file(uploaded_file, dataset_name: str | None, data_dir: Path):
    """Save uploaded file as a new dataset (v1) and create meta.json"""
    if not uploaded_file:
        raise ValueError("No file provided")
    name = dataset_name or f"dataset_{uuid.uuid4().hex[:8]}"
    ds_dir = data_dir / name
    ds_dir.mkdir(parents=True, exist_ok=True)
    version = 1
    fname = uploaded_file.name
    # sanitize filename a bit
    fname = fname.replace(" ", "_")
    saved_name = f"v{version}_{fname}"
    saved_path = ds_dir / saved_name
    with open(saved_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    meta = {
        "dataset_id": name,
        "created_at": datetime.utcnow().isoformat(),
        "versions": [
            {
                "version": version,
                "file": str(saved_path),
                "created_at": datetime.utcnow().isoformat()
            }
        ]
    }
    with open(ds_dir / "meta.json", "w") as m:
        json.dump(meta, m, indent=2)
    return name, saved_path

def load_meta(dataset_id: str, data_dir: Path):
    meta_path = data_dir / dataset_id / "meta.json"
    if not meta_path.exists():
        return None
    with open(meta_path, "r") as m:
        return json.load(m)

def read_file(path_like):
    p = Path(path_like)
    if not p.exists():
        return None
    try:
        if p.suffix.lower() in (".xls", ".xlsx"):
            return pd.read_excel(p)
        return pd.read_csv(p)
    except Exception as e:
        # raise or return None
        print("read_file error:", e)
        return None

def quick_summary(df: pd.DataFrame):
    cols = df.columns.tolist()
    summary = {
        "rows": int(df.shape[0]),
        "cols": int(df.shape[1]),
        "columns": {}
    }
    for c in cols:
        ser = df[c]
        summary["columns"][c] = {
            "dtype": str(ser.dtype),
            "n_missing": int(ser.isna().sum()),
            "n_unique": int(ser.nunique(dropna=True)),
        }
    summary["total_missing"] = int(df.isna().sum().sum())
    return summary

def append_version(dataset_id: str, df: pd.DataFrame, data_dir: Path, tag: str | None = None):
    ds_dir = data_dir / dataset_id
    meta_path = ds_dir / "meta.json"
    if not meta_path.exists():
        raise FileNotFoundError("dataset meta not found")
    with open(meta_path, "r") as m:
        meta = json.load(m)
    existing_versions = [v["version"] for v in meta["versions"]]
    version = (max(existing_versions) if existing_versions else 0) + 1
    tag_s = tag or "cleaned"
    fname = f"v{version}_{tag_s}.csv"
    saved_path = ds_dir / fname
    df.to_csv(saved_path, index=False)
    meta["versions"].append({
        "version": version,
        "file": str(saved_path),
        "created_at": datetime.utcnow().isoformat()
    })
    with open(meta_path, "w") as m:
        json.dump(meta, m, indent=2)
    return version, saved_path
