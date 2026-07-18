from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from models.database import get_db
from models import Profile
from knowledge.graph import _get_repo
from knowledge.profile_store import deserialize_dict

router = APIRouter()


@router.get("/graph")
def get_knowledge_graph(student_id: int = None, db: Session = Depends(get_db)):
    """
    返回知识图谱：大知识点 + 子知识点 + 三种关系。
    - nodes: 全部节点（含 is_leaf 标记区分大/子知识点、parent 指向所属大知识点）
    - edges: NEXT_OF（有向，实线箭头，学习顺序）
    - related_edges: RELATED_TO（无向，虚线，横向关联）
    - contains_edges: CONTAINS（大知识点 → 子知识点，用于视觉分组）
    传入 student_id 时，大知识点节点附带该学生的掌握度（0-100）。
    """
    repo = _get_repo()

    # 直接从 Neo4j 一次性拉全图（走 Cypher）
    from knowledge.graph import Neo4jGraphRepository

    if isinstance(repo, Neo4jGraphRepository):
        # 拉全部节点
        node_rows = repo._run("""
            MATCH (k:KnowledgePoint)
            RETURN k.name AS name,
                   k.difficulty AS difficulty,
                   k.kp_type AS kp_type,
                   k.exam_frequency AS exam_frequency,
                   k.description AS description,
                   k.is_leaf AS is_leaf,
                   k.parent AS parent
        """)
        # 拉三种边
        next_rows = repo._run("MATCH (a)-[:NEXT_OF]->(b) RETURN a.name AS s, b.name AS t")
        related_rows = repo._run("MATCH (a)-[:RELATED_TO]-(b) RETURN a.name AS s, b.name AS t")
        contains_rows = repo._run("MATCH (a)-[:CONTAINS]->(b) RETURN a.name AS s, b.name AS t")
    else:
        # dict 后端只有大知识点
        node_rows = []
        for kp in repo.get_all_kps():
            meta = repo.get_kp_metadata(kp)
            node_rows.append({
                "name": kp,
                "difficulty": meta.get("difficulty"),
                "kp_type": meta.get("kp_type"),
                "exam_frequency": meta.get("exam_frequency"),
                "description": meta.get("description"),
                "is_leaf": False,
                "parent": None,
            })
        next_rows = [{"s": k, "t": n} for k in repo.get_all_kps() for n in repo.get_next_kps(k)]
        related_rows = [{"s": k, "t": r} for k in repo.get_all_kps() for r in repo.get_related_kps(k)]
        contains_rows = []

    # 可选：读取学生画像掌握度（只应用到大知识点，子知识点不承载题库）
    mastery_map = {}
    if student_id is not None:
        profile = db.query(Profile).filter(Profile.student_id == student_id).first()
        if profile:
            raw = deserialize_dict(profile.kp_mastery)
            mastery_map = {k: round(v * 100) for k, v in raw.items()}

    nodes = []
    for r in node_rows:
        node = {
            "name": r["name"],
            "difficulty": r.get("difficulty") or "入门",
            "kp_type": r.get("kp_type") or "概念",
            "exam_frequency": r.get("exam_frequency") or "中",
            "description": r.get("description") or "",
            "is_leaf": bool(r.get("is_leaf")),
            "parent": r.get("parent") or None,
        }
        if not node["is_leaf"] and node["name"] in mastery_map:
            node["mastery"] = mastery_map[node["name"]]
        nodes.append(node)

    # 主干边（有向）
    edges = [{"source": r["s"], "target": r["t"]} for r in next_rows]

    # 横向边（无向去重）
    seen = set()
    related_edges = []
    for r in related_rows:
        pair = tuple(sorted([r["s"], r["t"]]))
        if pair in seen:
            continue
        seen.add(pair)
        related_edges.append({"source": pair[0], "target": pair[1]})

    # CONTAINS 边（大 → 子）
    contains_edges = [{"source": r["s"], "target": r["t"]} for r in contains_rows]

    return {
        "success": True,
        "data": {
            "nodes": nodes,
            "edges": edges,
            "related_edges": related_edges,
            "contains_edges": contains_edges,
        }
    }
