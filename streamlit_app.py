import streamlit as st, pandas as pd, os
from src.engine import generate_response
from src.storage import get_history,save,list_responses,update_status
from src.exports import to_excel

st.set_page_config(page_title="GBP Review Response Agent",page_icon="💬",layout="wide")
st.title("💬 GBP Intelligent Review Auto-Response Agent")
st.caption("Assignment 4 • Personalized responses, uniqueness checks, guardrails and human approval. No API key required.")
t1,t2,t3=st.tabs(["Generate response","Bulk Excel","Approval queue"])
with t1:
    a,b=st.columns(2)
    with a:
        rid=st.text_input("Review ID","R-2001")
        brand=st.text_input("Brand name","Green Fork Group")
        business=st.text_input("Business / store name","The Green Fork - T Nagar")
        category=st.selectbox("Business category",["Restaurant","Hotel","Healthcare","Retail","Banking","Automobile","Other"])
        rating=st.slider("Star rating",1,5,3)
    with b:
        language=st.selectbox("Response language",["English","Tamil","Hindi"])
        tone=st.text_input("Brand tone","Warm, professional and concise")
        review=st.text_area("Customer review","The food was delicious and staff were friendly, but service was slow.")
    if st.button("Generate response",type="primary"):
        d={"review_id":rid,"brand_name":brand,"business_name":business,"business_category":category,
           "review_text":review,"star_rating":rating,"language":language,"brand_tone":tone}
        result=generate_response(d,get_history(brand,business)); save(d,result); st.session_state["generated"]=result
    if st.session_state.get("generated"):
        r=st.session_state["generated"]
        st.subheader("Generated response")
        st.info(r["generated_response"])
        x,y,z=st.columns(3); x.metric("Sentiment",r["review_sentiment"]); y.metric("Uniqueness",r["response_uniqueness_score"]); z.metric("Guardrail",r["guardrail_status"])
        st.write("**Guardrail reason:**",r["guardrail_reason"] or "No sensitive trigger detected")
        st.write("**Approval:**",r["approval_status"]," • **Publishing:**",r["publishing_status"])
        st.warning("Publishing to Google Business Profile is intentionally not automated in this prototype. Review, approve and publish only after API access and permissions are configured.")
with t2:
    st.write("Excel must contain **Review Text**. Optional: Review ID, Business Name, Brand Name, Business Category, Star Rating, Language, Brand Tone.")
    f=st.file_uploader("Upload reviews workbook",type=["xlsx","xls"])
    if f and st.button("Generate bulk responses",type="primary"):
        df=pd.read_excel(f).fillna(""); results=[]; progress=st.progress(0)
        for i,(_,row) in enumerate(df.iterrows()):
            d={"review_id":row.get("Review ID","UNASSIGNED"),"business_name":row.get("Business Name",""),
               "brand_name":row.get("Brand Name",""),"business_category":row.get("Business Category",""),
               "review_text":row.get("Review Text",""),"star_rating":row.get("Star Rating",None),
               "language":row.get("Language","English"),"brand_tone":row.get("Brand Tone","warm, professional and concise")}
            try:
                r=generate_response(d,get_history(d["brand_name"],d["business_name"])); save(d,r); results.append(r)
            except Exception as e: results.append({"review_id":d["review_id"],"error_details":str(e)})
            progress.progress((i+1)/max(1,len(df)))
        st.success(f"Generated {len(results)} response(s)")
        st.download_button("Download response workbook",to_excel(results),"gbp_review_responses.xlsx")
with t3:
    rows=list_responses()
    if rows:
        df=pd.DataFrame(rows,columns=["DB ID","Review ID","Business","Sentiment","Response","Guardrail","Approval","Publishing","Created"])
        st.dataframe(df,use_container_width=True,hide_index=True)
        selected=st.number_input("Database row ID",min_value=1,step=1)
        c1,c2=st.columns(2)
        if c1.button("Approve selected"): update_status(int(selected),"Approved"); st.success("Approved. Refresh the page to see updated status.")
        if c2.button("Reject selected"): update_status(int(selected),"Rejected"); st.success("Rejected. Refresh the page to see updated status.")
    else: st.info("No responses have been generated yet.")
