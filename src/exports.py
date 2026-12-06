import pandas as pd
from io import BytesIO
def to_excel(rows):
    buf=BytesIO()
    with pd.ExcelWriter(buf,engine="openpyxl") as w:
        pd.DataFrame(rows).to_excel(w,index=False,sheet_name="Generated Responses")
    buf.seek(0); return buf.getvalue()
