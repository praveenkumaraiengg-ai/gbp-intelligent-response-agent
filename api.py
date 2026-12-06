from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import pandas as pd, io
from src.engine import generate_response
from src.storage import get_history, save, list_responses, update_status
from src.exports import to_excel
app=FastAPI(title="GBP Intelligent Review Response Agent",version="1.0.0")
class Review(BaseModel):
    review_id:str="UNASSIGNED"; business_name:str=""; brand_name:str=""
    business_category:str=""; review_text:str; star_rating:float|None=None
    reviewer_name:str=""; review_date:str=""; language:str="English"
    brand_tone:str="warm, professional and concise"
@app.get("/health")
def health(): return {"status":"ok","agent":"intelligent-response"}
@app.post("/generate")
def generate(payload:Review):
    d=payload.model_dump()
    history=get_history(d.get("brand_name"),d.get("business_name"))
    result=generate_response(d,history); save(d,result); return result
@app.get("/responses")
def responses():
    return [{"id":r[0],"review_id":r[1],"business_name":r[2],"sentiment":r[3],"response":r[4],
      "guardrail_status":r[5],"approval_status":r[6],"publishing_status":r[7],"created_at":r[8]} for r in list_responses()]
@app.post("/responses/{row_id}/approval")
def approval(row_id:int,status:str):
    if status not in ("Approved","Rejected"): raise HTTPException(400,"status must be Approved or Rejected")
    update_status(row_id,status); return {"id":row_id,"approval_status":status}
@app.post("/generate-excel")
async def bulk(file:UploadFile=File(...)):
    if not file.filename.lower().endswith((".xlsx",".xls")): raise HTTPException(400,"Upload Excel file")
    df=pd.read_excel(io.BytesIO(await file.read())).fillna("")
    if "Review Text" not in df.columns: raise HTTPException(400,"Excel must contain Review Text")
    out=[]
    for _,row in df.iterrows():
        d={"review_id":row.get("Review ID","UNASSIGNED"),"business_name":row.get("Business Name",""),
           "brand_name":row.get("Brand Name",""),"business_category":row.get("Business Category",""),
           "review_text":row.get("Review Text",""),"star_rating":row.get("Star Rating",None),
           "reviewer_name":row.get("Reviewer Name",""),"language":row.get("Language","English"),
           "brand_tone":row.get("Brand Tone","warm, professional and concise")}
        try:
            result=generate_response(d,get_history(d["brand_name"],d["business_name"]))
            save(d,result); out.append({**result,"publishing_status":"Pending"})
        except Exception as e:
            out.append({"review_id":d["review_id"],"error_details":str(e),"publishing_status":"Failed"})
    return StreamingResponse(io.BytesIO(to_excel(out)),media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      headers={"Content-Disposition":"attachment; filename=gbp_review_responses.xlsx"})
