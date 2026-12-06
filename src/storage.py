import sqlite3, os, json
from pathlib import Path
from datetime import datetime, timezone
DB=os.getenv("DATABASE_PATH","data/responses.db")
def connect():
    Path(DB).parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS responses(
      id INTEGER PRIMARY KEY AUTOINCREMENT, review_id TEXT, brand_name TEXT, business_name TEXT,
      review_text TEXT, generated_response TEXT, sentiment TEXT, uniqueness REAL,
      guardrail_status TEXT, approval_status TEXT, publishing_status TEXT, created_at TEXT)""")
    c.commit(); return c
def save(review,result):
    c=connect()
    c.execute("""INSERT INTO responses(review_id,brand_name,business_name,review_text,generated_response,sentiment,uniqueness,guardrail_status,approval_status,publishing_status,created_at)
      VALUES(?,?,?,?,?,?,?,?,?,?,?)""",(result["review_id"],review.get("brand_name",""),result["business_name"],
      review.get("review_text",""),result["generated_response"],result["review_sentiment"],result["response_uniqueness_score"],
      result["guardrail_status"],result["approval_status"],result["publishing_status"],datetime.now(timezone.utc).isoformat()))
    c.commit(); c.close()
def get_history(brand_name=None,business_name=None):
    c=connect()
    q="SELECT generated_response FROM responses WHERE 1=1"; args=[]
    if brand_name: q+=" AND brand_name=?"; args.append(brand_name)
    if business_name: q+=" AND business_name=?"; args.append(business_name)
    rows=c.execute(q,args).fetchall(); c.close()
    return [x[0] for x in rows]
def list_responses():
    c=connect(); rows=c.execute("SELECT id,review_id,business_name,sentiment,generated_response,guardrail_status,approval_status,publishing_status,created_at FROM responses ORDER BY id DESC").fetchall(); c.close()
    return rows
def update_status(row_id,status):
    c=connect()
    c.execute("UPDATE responses SET approval_status=? WHERE id=?",(status,row_id)); c.commit(); c.close()
