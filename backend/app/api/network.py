from fastapi import APIRouter, Depends, Query
from sqlalchemy import bindparam, text
from sqlalchemy.orm import Session

from app.db.database import get_db

router = APIRouter(tags=["network"])


@router.get("/network")
def get_network(
    tissue: str | None = None,
    keyword: str | None = None,
    node_type: str | None = None,
    edge_type: str | None = None,
    confidence: float | None = Query(None, ge=0, le=1),
    limit: int = Query(1000, ge=1, le=5000),
    db: Session = Depends(get_db),
):
    node_where = []
    params: dict = {"limit": limit}
    if tissue:
        node_where.append("(n.tissue_id=:tissue_exact OR ti.tissue_name_en LIKE :tissue OR ti.tissue_name_cn LIKE :tissue)")
        params.update(tissue=f"%{tissue.strip()}%", tissue_exact=tissue.strip())
    if keyword:
        node_where.append("(n.node_name LIKE :keyword OR n.entity_id LIKE :keyword OR n.node_id LIKE :keyword)")
        params["keyword"] = f"%{keyword.strip()}%"
    if node_type:
        node_where.append("n.node_type=:node_type")
        params["node_type"] = node_type
    node_clause = " WHERE " + " AND ".join(node_where) if node_where else ""
    node_sql = """SELECT n.node_id AS id,n.node_name AS label,n.node_type AS type,n.entity_id,
                         COALESCE(ti.tissue_name_en,ti.tissue_name_cn,n.tissue_id,'Unspecified') AS tissue,
                         COALESCE(n.description,'') AS description
                    FROM network_nodes n LEFT JOIN tissue_info ti ON ti.tissue_id=n.tissue_id""" + node_clause + " ORDER BY n.node_id LIMIT :limit"
    selected_nodes = [dict(row) for row in db.execute(text(node_sql), params).mappings().all()]
    selected_ids = [row["id"] for row in selected_nodes]

    edge_where = []
    edge_params: dict = {"limit": limit * 4}
    if tissue:
        edge_where.append("(e.tissue_id=:tissue_exact OR ti.tissue_name_en LIKE :tissue OR ti.tissue_name_cn LIKE :tissue)")
        edge_params.update(tissue=f"%{tissue.strip()}%", tissue_exact=tissue.strip())
    if edge_type:
        edge_where.append("e.edge_type=:edge_type")
        edge_params["edge_type"] = edge_type
    if confidence is not None:
        edge_where.append("COALESCE(e.confidence,0)>=:confidence")
        edge_params["confidence"] = confidence
    if keyword or node_type:
        if not selected_ids:
            return {"nodes": [], "edges": [], "statistics": {"node_count": 0, "edge_count": 0}, "data_status": "mysql-live"}
        edge_where.append("(e.source_node_id IN :node_ids OR e.target_node_id IN :node_ids)")
        edge_params["node_ids"] = selected_ids
    edge_clause = " WHERE " + " AND ".join(edge_where) if edge_where else ""
    edge_stmt = text("""SELECT e.edge_id AS id,e.source_node_id AS source,e.target_node_id AS target,
                               e.edge_type AS type,COALESCE(e.score,0) AS score,COALESCE(e.confidence,0) AS confidence
                          FROM network_edges e LEFT JOIN tissue_info ti ON ti.tissue_id=e.tissue_id""" + edge_clause + " ORDER BY e.edge_id LIMIT :limit")
    if "node_ids" in edge_params:
        edge_stmt = edge_stmt.bindparams(bindparam("node_ids", expanding=True))
    edges = []
    for row in db.execute(edge_stmt, edge_params).mappings().all():
        item = dict(row)
        item["score"] = float(item["score"] or 0)
        item["confidence"] = float(item["confidence"] or 0)
        edges.append(item)

    if keyword or node_type:
        connected = sorted({value for edge in edges for value in (edge["source"], edge["target"])})
        if connected:
            stmt = text("""SELECT n.node_id AS id,n.node_name AS label,n.node_type AS type,n.entity_id,
                                COALESCE(ti.tissue_name_en,ti.tissue_name_cn,n.tissue_id,'Unspecified') AS tissue,
                                COALESCE(n.description,'') AS description
                           FROM network_nodes n LEFT JOIN tissue_info ti ON ti.tissue_id=n.tissue_id
                          WHERE n.node_id IN :ids""").bindparams(bindparam("ids", expanding=True))
            selected_nodes = [dict(row) for row in db.execute(stmt, {"ids": connected}).mappings().all()]
    else:
        allowed = {row["id"] for row in selected_nodes}
        edges = [edge for edge in edges if edge["source"] in allowed and edge["target"] in allowed]
    return {
        "nodes": selected_nodes,
        "edges": edges,
        "statistics": {"node_count": len(selected_nodes), "edge_count": len(edges)},
        "data_status": "mysql-live",
    }
