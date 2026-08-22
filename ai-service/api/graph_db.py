"""
graph_db.py – Neo4j connection pool & schema bootstrap.

Nodes : User, Product, Category, Query
Edges : DA_XEM (viewed), DA_TIM_KIEM (searched), THUOC_VE (belongs_to),
        TUONG_TAC (weighted interaction)
"""

import logging
from neo4j import GraphDatabase
from django.conf import settings

logger = logging.getLogger(__name__)

_driver = None


def get_driver():
    """Return a singleton Neo4j driver instance."""
    global _driver
    if _driver is None:
        _driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
        )
        logger.info("Neo4j driver created → %s", settings.NEO4J_URI)
    return _driver


def close_driver():
    """Shutdown the driver (call on app teardown)."""
    global _driver
    if _driver:
        _driver.close()
        _driver = None
        logger.info("Neo4j driver closed.")


def init_schema():
    """
    Create uniqueness constraints & indexes once.
    Safe to call multiple times (IF NOT EXISTS).
    """
    constraints = [
        "CREATE CONSTRAINT IF NOT EXISTS FOR (u:User)     REQUIRE u.user_id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (p:Product)  REQUIRE p.product_id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (c:Category) REQUIRE c.name IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (q:Query)    REQUIRE q.text IS UNIQUE",
    ]
    driver = get_driver()
    with driver.session() as session:
        for cypher in constraints:
            session.run(cypher)
    logger.info("Neo4j schema initialised (constraints created).")


# --------------- Node helpers ---------------

def ensure_user(tx, user_id: int, username: str = ""):
    tx.run(
        "MERGE (u:User {user_id: $uid}) "
        "ON CREATE SET u.username = $name, u.created_at = datetime() ",
        uid=user_id, name=username,
    )


def ensure_product(tx, product_id: int, name: str = "", category: str = ""):
    tx.run(
        "MERGE (p:Product {product_id: $pid}) "
        "ON CREATE SET p.name = $name, p.created_at = datetime() ",
        pid=product_id, name=name,
    )
    if category:
        tx.run(
            "MERGE (c:Category {name: $cat}) "
            "MERGE (p:Product {product_id: $pid}) "
            "MERGE (p)-[:THUOC_VE]->(c) ",
            cat=category, pid=product_id,
        )


def ensure_query(tx, user_id: int, query_text: str):
    tx.run(
        "MERGE (q:Query {text: $text}) "
        "WITH q "
        "MATCH (u:User {user_id: $uid}) "
        "MERGE (u)-[:DA_TIM_KIEM {at: datetime()}]->(q) ",
        text=query_text, uid=user_id,
    )


def record_view(tx, user_id: int, product_id: int):
    tx.run(
        "MATCH (u:User {user_id: $uid}), (p:Product {product_id: $pid}) "
        "MERGE (u)-[r:DA_XEM]->(p) "
        "ON CREATE SET r.count = 1, r.first_at = datetime() "
        "ON MATCH  SET r.count = r.count + 1 "
        "SET r.last_at = datetime() ",
        uid=user_id, pid=product_id,
    )


# --------------- Weighted interaction edge ---------------

def upsert_interaction_weight(tx, user_id: int, product_id: int, weight: float):
    """
    Create or update the TUONG_TAC edge with the computed weight W(u,p).
    """
    tx.run(
        "MATCH (u:User {user_id: $uid}), (p:Product {product_id: $pid}) "
        "MERGE (u)-[r:TUONG_TAC]->(p) "
        "SET r.weight = $w, r.updated_at = datetime() ",
        uid=user_id, pid=product_id, w=weight,
    )


# --------------- Query helpers for RAG context ---------------

def get_user_interaction_context(user_id: int, limit: int = 10):
    """
    Return a list of dicts describing what Products & Categories
    a user has interacted with (ordered by weight desc).
    """
    driver = get_driver()
    query = """
    MATCH (u:User {user_id: $uid})-[r:TUONG_TAC]->(p:Product)
    OPTIONAL MATCH (p)-[:THUOC_VE]->(c:Category)
    RETURN p.product_id AS product_id,
           p.name       AS product_name,
           c.name       AS category,
           r.weight     AS weight
    ORDER BY r.weight DESC
    LIMIT $lim
    """
    with driver.session() as session:
        result = session.run(query, uid=user_id, lim=limit)
        return [dict(record) for record in result]


def get_user_search_history(user_id: int, limit: int = 5):
    driver = get_driver()
    query = """
    MATCH (u:User {user_id: $uid})-[r:DA_TIM_KIEM]->(q:Query)
    RETURN q.text AS query_text, r.at AS searched_at
    ORDER BY r.at DESC
    LIMIT $lim
    """
    with driver.session() as session:
        result = session.run(query, uid=user_id, lim=limit)
        return [dict(record) for record in result]
