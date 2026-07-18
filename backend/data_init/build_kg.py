"""
build_kg.py
构建/重建 Neo4j 知识图谱 —— 从 KNOWLEDGE_GRAPH 字典读取数据，
写入 Neo4j 图数据库（创建节点 + 关系）。

用法：
  cd backend
  python -m data_init.build_kg
  python -m data_init.build_kg --clear   # 先清空再重建
"""
import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from config import settings
from knowledge.graph import (
    KNOWNLEDGE_GRAPH,
    SUB_KNOWLEDGE_POINTS,
    SUB_RELATED_EDGES,
    SUB_NEXT_CHAINS,
)


CREATION_CYPHER = """
// 创建唯一性约束
CREATE CONSTRAINT unique_kp_name IF NOT EXISTS
FOR (k:KnowledgePoint) REQUIRE k.name IS UNIQUE
"""

CLEAR_CYPHER = """
MATCH (k:KnowledgePoint) DETACH DELETE k
"""


def build_graph(clear_first: bool = False):
    """连接 Neo4j 并构建知识图谱"""
    from neo4j import GraphDatabase

    print(f"🔗 连接 Neo4j: {settings.NEO4J_URI}")
    driver = GraphDatabase.driver(
        settings.NEO4J_URI,
        auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
    )
    driver.verify_connectivity()
    print("✅ 连接成功")

    with driver.session(database="neo4j") as session:
        if clear_first:
            print("🧹 清空已有数据...")
            session.run(CLEAR_CYPHER)

        print("📋 创建约束...")
        session.run(CREATION_CYPHER)

        node_count = 0
        edge_count = 0

        # 创建节点
        for kp_name, attrs in KNOWNLEDGE_GRAPH.items():
            session.run(
                """
                MERGE (k:KnowledgePoint {name: $name})
                SET k.difficulty = $difficulty,
                    k.kp_type = $kp_type,
                    k.exam_frequency = $exam_frequency,
                    k.description = $description
                """,
                name=kp_name,
                difficulty=attrs.get("difficulty", "入门"),
                kp_type=attrs.get("kp_type", "概念"),
                exam_frequency=attrs.get("exam_frequency", "中"),
                description=attrs.get("description", ""),
            )
            node_count += 1

        # 创建关系
        for kp_name, attrs in KNOWNLEDGE_GRAPH.items():
            for next_kp in attrs.get("next", []):
                session.run(
                    """
                    MATCH (a:KnowledgePoint {name: $from_kp})
                    MATCH (b:KnowledgePoint {name: $to_kp})
                    MERGE (a)-[:NEXT_OF]->(b)
                    """,
                    from_kp=kp_name,
                    to_kp=next_kp,
                )
                edge_count += 1
                print(f"  {kp_name} ──NEXT_OF──> {next_kp}")

        # 创建横向 RELATED_TO 关系（无向：只建一条边，前端渲染为无箭头虚线）
        related_edge_count = 0
        seen_pairs = set()
        for kp_name, attrs in KNOWNLEDGE_GRAPH.items():
            for related_kp in attrs.get("related", []):
                pair = tuple(sorted([kp_name, related_kp]))
                if pair in seen_pairs:
                    continue
                seen_pairs.add(pair)
                session.run(
                    """
                    MATCH (a:KnowledgePoint {name: $from_kp})
                    MATCH (b:KnowledgePoint {name: $to_kp})
                    MERGE (a)-[:RELATED_TO]->(b)
                    """,
                    from_kp=pair[0],
                    to_kp=pair[1],
                )
                related_edge_count += 1
                print(f"  {pair[0]} ──RELATED_TO── {pair[1]}")

        # 创建子知识点节点（is_leaf=true 标记，与大知识点区分）
        sub_node_count = 0
        for sub_name, attrs in SUB_KNOWLEDGE_POINTS.items():
            session.run(
                """
                MERGE (k:KnowledgePoint {name: $name})
                SET k.difficulty = $difficulty,
                    k.kp_type = $kp_type,
                    k.description = $description,
                    k.is_leaf = true,
                    k.parent = $parent
                """,
                name=sub_name,
                difficulty=attrs.get("difficulty", "入门"),
                kp_type=attrs.get("kp_type", "概念"),
                description=attrs.get("description", ""),
                parent=attrs.get("parent", ""),
            )
            sub_node_count += 1

        # 大知识点 -[CONTAINS]-> 子知识点
        contain_count = 0
        for sub_name, attrs in SUB_KNOWLEDGE_POINTS.items():
            parent = attrs.get("parent")
            if not parent:
                continue
            session.run(
                """
                MATCH (p:KnowledgePoint {name: $parent})
                MATCH (c:KnowledgePoint {name: $child})
                MERGE (p)-[:CONTAINS]->(c)
                """,
                parent=parent,
                child=sub_name,
            )
            contain_count += 1

        # 子知识点内部的 NEXT_OF 主干链
        sub_next_count = 0
        for chain in SUB_NEXT_CHAINS:
            for i in range(len(chain) - 1):
                session.run(
                    """
                    MATCH (a:KnowledgePoint {name: $from_kp})
                    MATCH (b:KnowledgePoint {name: $to_kp})
                    MERGE (a)-[:NEXT_OF]->(b)
                    """,
                    from_kp=chain[i],
                    to_kp=chain[i + 1],
                )
                sub_next_count += 1

        # 子知识点跨父的 RELATED_TO 关系（无向去重）
        sub_related_count = 0
        seen_sub_pairs = set()
        for a, b in SUB_RELATED_EDGES:
            pair = tuple(sorted([a, b]))
            if pair in seen_sub_pairs:
                continue
            seen_sub_pairs.add(pair)
            session.run(
                """
                MATCH (a:KnowledgePoint {name: $from_kp})
                MATCH (b:KnowledgePoint {name: $to_kp})
                MERGE (a)-[:RELATED_TO]->(b)
                """,
                from_kp=pair[0],
                to_kp=pair[1],
            )
            sub_related_count += 1

        # 验证
        result = session.run("MATCH (k:KnowledgePoint) RETURN count(k) AS cnt")
        total = result.single()["cnt"]

    driver.close()
    print(
        f"\n✅ 知识图谱构建完成:\n"
        f"  总节点: {total} (含 {sub_node_count} 个子知识点)\n"
        f"  主干 NEXT_OF: {edge_count} 条 + 子链 {sub_next_count} 条\n"
        f"  横向 RELATED_TO: {related_edge_count} 条 + 子横向 {sub_related_count} 条\n"
        f"  CONTAINS 边: {contain_count} 条"
    )


def main():
    parser = argparse.ArgumentParser(description="构建 Neo4j 知识图谱")
    parser.add_argument("--clear", action="store_true", help="先清空旧数据再重建")
    args = parser.parse_args()

    if settings.GRAPH_BACKEND != "neo4j" and not settings.NEO4J_URI:
        print("❌ 未配置 Neo4j 连接信息。请设置环境变量：")
        print("   NEO4J_URI=bolt://localhost:7687")
        print("   NEO4J_USER=neo4j")
        print("   NEO4J_PASSWORD=yourpassword")
        print("   GRAPH_BACKEND=neo4j")
        sys.exit(1)

    try:
        build_graph(clear_first=args.clear)
    except Exception as e:
        print(f"❌ 构建失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
