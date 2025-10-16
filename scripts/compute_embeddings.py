import json
import os
import sys
from pathlib import Path
from typing import List

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from src.utils.embeddings import hashed_embedding  # noqa: E402


DIM = int(os.getenv("EMBED_DIM", "16"))


def process_jsonl(path: str, kind: str):
    tmp_path = path + ".tmp"
    with open(path, "r", encoding="utf-8") as fin, open(tmp_path, "w", encoding="utf-8") as fout:
        for line in fin:
            if not line.strip():
                continue
            obj = json.loads(line)
            if kind == "firm":
                basis = " ".join([
                    " ".join(obj.get("thesis_keywords", [])),
                    obj.get("thesis_quote", ""),
                ])
                obj["firm_embedding"] = hashed_embedding(basis)
            else:
                basis = " ".join([
                    " ".join(obj.get("partner_thesis_keywords", [])),
                    obj.get("partner_thesis_quote", ""),
                    obj.get("bio_snippet", ""),
                ])
                obj["partner_embedding"] = hashed_embedding(basis)
            fout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    os.replace(tmp_path, path)


def main():
    base = ROOT_DIR / "data"
    firms_path = base / "vc_firms.jsonl"
    partners_path = base / "vc_partners.jsonl"
    if os.path.exists(firms_path):
        process_jsonl(str(firms_path), "firm")
    if os.path.exists(partners_path):
        process_jsonl(str(partners_path), "partner")


if __name__ == "__main__":
    main()
