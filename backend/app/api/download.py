from __future__ import annotations

import csv
import json
from datetime import date, datetime
from decimal import Decimal
from io import StringIO
from typing import Any, Iterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import text

from app.db.database import engine

router = APIRouter(tags=["downloads", "help"])


DATASETS: dict[str, dict[str, Any]] = {
    "enhancer_bed": {
        "name": "Enhancer Core Coordinates", "category": "Enhancer Core Data", "format": "BED",
        "description": "Current enhancer coordinates, identifiers, conservation scores, genomic context, and reference assembly.",
        "data_type": "enhancer_basic", "table": "enhancer",
        "columns": ["chr", "start_pos", "end_pos", "enh_id", "conservation_score", "genome_region", "genome_version"],
        "query": "SELECT chr,start_pos,end_pos,enh_id,conservation_score,genome_region,genome_version FROM enhancer ORDER BY chr,start_pos,enh_id",
    },
    "enhancer_tsv": {
        "name": "Complete Enhancer Attributes", "category": "Enhancer Core Data", "format": "TSV",
        "description": "Enhancer coordinates, tissue counts, TSI, activity categories, and active tissues.",
        "data_type": "enhancer_basic", "table": "enhancer",
        "columns": ["enh_id", "chr", "start_pos", "end_pos", "length", "genome_region", "conservation_score", "genome_version", "num_tissues_present", "tsi", "category", "active_tissues"],
        "query": """SELECT e.enh_id,e.chr,e.start_pos,e.end_pos,e.length,e.genome_region,e.conservation_score,e.genome_version,
                          et.num_tissues_present,et.tsi,et.category,et.active_tissues
                     FROM enhancer e LEFT JOIN enhancer_tissue et ON et.enh_id=e.enh_id
                    ORDER BY e.chr,e.start_pos,e.enh_id""",
    },
    "enhancer_transcript_csv": {
        "name": "Enhancer–Transcript Associations", "category": "Gene and Transcript Associations", "format": "CSV",
        "description": "Enhancer, transcript, and gene associations with TSS distance and supporting evidence.",
        "data_type": "enhancer_transcript", "table": "enhancer_transcript",
        "columns": ["enh_id", "transcript_id", "gene_id", "gene_name", "distance_to_tss", "relation_score", "evidence_type"],
        "query": """SELECT r.enh_id,r.transcript_id,t.gene_id,g.gene_name,r.distance_to_tss,r.relation_score,r.evidence_type
                     FROM enhancer_transcript r JOIN transcript t ON t.transcript_id=r.transcript_id
                     JOIN gene g ON g.gene_id=t.gene_id ORDER BY r.enh_id,r.transcript_id""",
    },
    "erna_csv": {
        "name": "eRNA Expression", "category": "eRNA Expression", "format": "CSV",
        "description": "Tissue-resolved enhancer RNA expression levels and confidence scores.",
        "data_type": "enhancer_erna", "table": "enhancer_erna",
        "columns": ["enh_id", "tissue_id", "tissue", "expression_level", "expression_type", "confidence_score"],
        "query": "SELECT enh_id,tissue_id,tissue,expression_level,expression_type,confidence_score FROM enhancer_erna ORDER BY enh_id,tissue_id",
    },
    "multiomics_tsv": {
        "name": "Multi-omics Association Summary", "category": "Multi-omics Annotations", "format": "TSV",
        "description": "Enhancer-level counts of CpG, SNP, transposable element, super-enhancer, and TFBS associations.",
        "data_type": "multiomics_cpg", "table": "enhancer",
        "columns": ["enh_id", "cpg_count", "snp_count", "te_count", "super_count", "tfbs_count"],
        "query": """SELECT e.enh_id,
                      (SELECT COUNT(*) FROM enhancer_cpg x WHERE x.enh_id=e.enh_id) cpg_count,
                      (SELECT COUNT(*) FROM enhancer_snp x WHERE x.enh_id=e.enh_id) snp_count,
                      (SELECT COUNT(*) FROM enhancer_te x WHERE x.enh_id=e.enh_id) te_count,
                      (SELECT COUNT(*) FROM enhancer_super x WHERE x.enh_id=e.enh_id) super_count,
                      (SELECT COUNT(*) FROM tfbs x WHERE x.enh_id=e.enh_id) tfbs_count
                      FROM enhancer e ORDER BY e.enh_id""",
    },
    "samples_tsv": {
        "name": "Sample Metadata", "category": "Samples and Expression", "format": "TSV",
        "description": "Current sample, tissue, BioProject, and BioSample metadata.",
        "data_type": "sample_expression", "table": "sample",
        "columns": ["srr_id", "tissue_id", "tissue", "bioproject", "biosample"],
        "query": "SELECT srr_id,tissue_id,tissue,bioproject,biosample FROM sample ORDER BY srr_id",
    },
    "network_json": {
        "name": "Regulatory Network Nodes and Edges", "category": "Regulatory Networks", "format": "JSON",
        "description": "Current regulatory network nodes and edges formatted for Cytoscape.js.",
        "data_type": "network_edges", "table": "network_nodes", "json_network": True,
    },
}


FAQS = [
    {"question": "How do I search enhancers by genomic coordinates?", "answer": "Select a chromosome and enter start and end coordinates on the Enhancer Search page.", "category": "Search Guide"},
    {"question": "What does TSI represent?", "answer": "A TSI closer to 1 indicates enhancer activity concentrated in fewer tissues.", "category": "Search Guide"},
    {"question": "When can newly imported data be downloaded?", "answer": "After administrator approval, the Downloads page immediately exports the current MySQL release.", "category": "Data Downloads"},
]


def _json_default(value: Any):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return str(value)


@router.get("/downloads")
def get_downloads():
    items = []
    with engine.connect() as connection:
        for key, item in DATASETS.items():
            if item.get("json_network"):
                count = (connection.scalar(text("SELECT COUNT(*) FROM network_nodes")) or 0) + (connection.scalar(text("SELECT COUNT(*) FROM network_edges")) or 0)
            else:
                count = connection.scalar(text(f"SELECT COUNT(*) FROM `{item['table']}`")) or 0
            updated = connection.scalar(
                text("SELECT MAX(created_at) FROM data_versions WHERE data_type=:data_type AND state IN ('active','rollback')"),
                {"data_type": item["data_type"]},
            )
            items.append({
                "key": key,
                "name": item["name"],
                "category": item["category"],
                "format": item["format"],
                "description": item["description"],
                "updated_at": updated.isoformat() if updated else "Not yet released",
                "size": f"{count:,} records",
                "record_count": count,
            })
    return {"total": len(items), "items": items, "is_mock": False, "data_status": "mysql-live"}


def _delimited_stream(item: dict[str, Any]) -> Iterator[bytes]:
    delimiter = "," if item["format"] == "CSV" else "\t"
    buffer = StringIO(newline="")
    writer = csv.writer(buffer, delimiter=delimiter, lineterminator="\n")
    if item["format"] == "BED":
        writer.writerow([f"# {' | '.join(item['columns'])}"])
    else:
        writer.writerow(item["columns"])
    yield ("\ufeff" + buffer.getvalue()).encode("utf-8")
    buffer.seek(0); buffer.truncate(0)
    with engine.connect() as connection:
        result = connection.execution_options(stream_results=True).execute(text(item["query"]))
        for row in result:
            writer.writerow([_json_default(value) if value is not None else "" for value in row])
            yield buffer.getvalue().encode("utf-8")
            buffer.seek(0); buffer.truncate(0)


def _network_stream() -> Iterator[bytes]:
    yield b'{"nodes":['
    with engine.connect() as connection:
        first = True
        nodes = connection.execution_options(stream_results=True).execute(text(
            "SELECT node_id AS id,node_name AS label,node_type AS type,entity_id,tissue_id AS tissue,description FROM network_nodes ORDER BY node_id"
        )).mappings()
        for row in nodes:
            if not first:
                yield b"," 
            first = False
            yield json.dumps(dict(row), ensure_ascii=False, default=_json_default).encode("utf-8")
        yield b'],"edges":['
        first = True
        edges = connection.execution_options(stream_results=True).execute(text(
            "SELECT edge_id AS id,source_node_id AS source,target_node_id AS target,edge_type AS type,score,confidence,tissue_id FROM network_edges ORDER BY edge_id"
        )).mappings()
        for row in edges:
            if not first:
                yield b"," 
            first = False
            yield json.dumps(dict(row), ensure_ascii=False, default=_json_default).encode("utf-8")
    yield b"]}"


@router.get("/downloads/{dataset_key}")
def download_dataset(dataset_key: str):
    item = DATASETS.get(dataset_key)
    if not item:
        raise HTTPException(status_code=404, detail="Download dataset not found.")
    extension = item["format"].lower()
    media = "application/json" if extension == "json" else "text/csv" if extension == "csv" else "text/tab-separated-values"
    stream = _network_stream() if item.get("json_network") else _delimited_stream(item)
    return StreamingResponse(
        stream,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{dataset_key}.{extension}"'},
    )


@router.get("/help/faqs")
def get_faqs():
    return {"total": len(FAQS), "items": FAQS}
