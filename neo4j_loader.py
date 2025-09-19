"""
neo4j_loader.py — load parsed manuals into Neo4j Aura
"""

import os
import json
from dotenv import load_dotenv
from pathlib import Path
from typing import Tuple

from neo4j import GraphDatabase, Session

# -----------------------------
# Connection
# -----------------------------
load_dotenv()

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE")

if not all([NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD, NEO4J_DATABASE]):
    raise SystemExit("❌ Missing Neo4j env vars. Ensure .env has NEO4J_URI/USERNAME/PASSWORD/DATABASE")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))


# -----------------------------
# Helpers
# -----------------------------

UPSERT_PRODUCT_MANUAL = """
MERGE (p:Product {product_id: $product_id})
  ON CREATE SET p.name = $product_name
MERGE (m:Manual {id: $manual_id})
  ON CREATE SET m.title = $manual_title
MERGE (p)-[:HAS_MANUAL]->(m)
"""

UPSERT_PAGE_AND_LINK = """
MERGE (pg:Page {manual_id: $manual_id, page_number: $page_number})
  ON CREATE SET pg.text = $text
MERGE (m:Manual {id: $manual_id})
MERGE (m)-[:HAS_PAGE]->(pg)
"""

SET_MANUAL_PAGECOUNT = """
MATCH (m:Manual {id: $manual_id})
SET m.page_count = $page_count
"""


def infer_from_filename(manual_id: str) -> Tuple[str, str, str]:
    """
    Infer product and manual metadata from a manual_id.
    """
    product_name = manual_id
    product_id = manual_id.lower()
    manual_title = f"Manual for {product_name}"
    return product_id, product_name, manual_title


def load_manual_jsonl(session: Session, jsonl_path: Path) -> None:
    """
    Load a parsed manual (JSONL file) into Neo4j.
    """
    manual_id = jsonl_path.stem

    product_id, product_name, manual_title = infer_from_filename(manual_id)

    # Create product + manual
    session.run(
        UPSERT_PRODUCT_MANUAL,
        product_id=product_id,
        product_name=product_name,
        manual_id=manual_id,
        manual_title=manual_title,
    )

    # Insert pages
    page_count = 0
    with open(jsonl_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            page_number = int(rec["page_number"])
            text = rec.get("text", "") or ""
            session.run(
                UPSERT_PAGE_AND_LINK,
                manual_id=manual_id,
                page_number=page_number,
                text=text,
            )
            page_count = max(page_count, page_number)

    # Save page_count on the Manual node for convenience
    session.run(SET_MANUAL_PAGECOUNT, manual_id=manual_id, page_count=page_count)
    print(f"✅ Loaded manual {manual_id} | pages: {page_count}")


if __name__ == "__main__":
    out_dir = Path("out")
    files = sorted(out_dir.glob("*.jsonl"))
    if not files:
        raise SystemExit("❌ No JSONL files found in ./out. Run parser first.")

    with driver.session(database=NEO4J_DATABASE) as session:
        for path in files:
            load_manual_jsonl(session, path)

    print("🎉 Done. Manuals & pages are in Neo4j Aura.")
