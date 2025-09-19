"""
parser.py — per-page PDF parsing using the best single method: PyMuPDFLoader
"""

import json
from pathlib import Path

from langchain_community.document_loaders import PyMuPDFLoader  # best single-choice extractor


def parse_pdf(pdf_path: Path, output_dir: Path) -> Path:
    """
    Parse a PDF into per-page JSONL using LangChain's PyMuPDFLoader.
    Each record: { id, page_number, text }.
    Prints page count and returns the output file path.
    """
    doc_id = pdf_path.stem

    loader = PyMuPDFLoader(str(pdf_path))
    page_docs = loader.load()

    print(f"{pdf_path.name}: {len(page_docs)} pages detected (id={doc_id})")

    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{doc_id}.jsonl"

    with open(output_file, "w", encoding="utf-8") as f:
        for page_number, doc in enumerate(page_docs, start=1):
            record = {
                "id": doc_id,
                "page_number": page_number,
                "text": doc.page_content or ""
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    return output_file


if __name__ == "__main__":
    input_dir = Path("data")
    output_dir = Path("out")
    output_dir.mkdir(exist_ok=True)

    for pdf_file in sorted(input_dir.glob("*.pdf")):
        out_path = parse_pdf(pdf_file, output_dir)
        print(f"Saved -> {out_path}")
