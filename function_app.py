import azure.functions as func
from azure.ai.formrecognizer import DocumentAnalysisClient
from azure.core.credentials import AzureKeyCredential
import pandas as pd
from io import BytesIO
from openpyxl import load_workbook
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter
import logging
import requests
import os,json
from datetime import datetime

from functions.format import format_table

#ONLY FOR LOCAL TESTING
if os.path.exists(".env"):
    from dotenv import load_dotenv
    load_dotenv()

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)

@app.route(route="http_scrapper")
def http_scrapper(req: func.HttpRequest) -> func.HttpResponse:
    PDF_URL = os.environ.get("PDF_URL")
    ENDPOINT = os.environ.get("ENDPOINT")
    API_KEY = os.environ.get("API_KEY")
    # 1️⃣ Descargar PDF
    r = requests.get(PDF_URL)
    r.raise_for_status()
    pdf_bytes = r.content

    # 2️⃣ Cliente Document Intelligence
    client = DocumentAnalysisClient(
        endpoint=ENDPOINT,
        credential=AzureKeyCredential(API_KEY)
    )

    # 3️⃣ Analizar PDF
    poller = client.begin_analyze_document(
        model_id="prebuilt-layout",
        document=pdf_bytes
    )
    result = poller.result()
    # using 4 spaces for indentation
    print(len(result.tables))
    #Save table
    tables_json = []
    for t in result.tables:
        tables_json.append({
            "row_count": t.row_count,
            "column_count": t.column_count,
            "cells": [
                {
                    "row_index": c.row_index,
                    "column_index": c.column_index,
                    "content": c.content
                }
                for c in t.cells
            ]
        })
    rows=format_table(tables_json)
    columns = [
        "Account Name","Organization Type","Physical Health","Part 2",
        "Admission Discharge Transfer","Laboratory","Radiology",
        "Transcription Notes","Continuity of Care Documents","Discharge Summaries"
    ]

    # crear dataframe desde array
    df = pd.DataFrame(rows, columns=columns)

    # score (igual que antes)
    df["Score"] = (
        (df["Admission Discharge Transfer"] == "Yes").astype(int)
        * (
            1
            + 2 * (df["Continuity of Care Documents"] == "Yes").astype(int)
            + (df["Discharge Summaries"] == "Yes").astype(int)
        )
    )

    # excel en memoria
    buffer = BytesIO()
    df.to_excel(buffer, index=False, sheet_name="Sheet1")
    buffer.seek(0)

    wb = load_workbook(buffer)
    ws = wb["Sheet1"]

    end_row = ws.max_row
    end_col = ws.max_column
    ref = f"A1:{get_column_letter(end_col)}{end_row}"

    table = Table(displayName="Data", ref=ref)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium9",
        showRowStripes=True
    )
    ws.add_table(table)

    out = BytesIO()
    wb.save(out)
    out.seek(0)
    return func.HttpResponse(
        body=out.read(),
        status_code=200,
        headers={
            "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "Content-Disposition": "attachment; filename=table_all.xlsx"
        }
    )


# 👇 For local testing!
if __name__ == "__main__":
    class DummyReq:
        params = {}
        def get_json(self):
            return {}

    # ejecutar función
    resp = http_scrapper(DummyReq())
    data = resp.get_body()

    # asegurar carpeta test/
    os.makedirs("test", exist_ok=True)

    # nombre con timestamp
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = f"test/test_{ts}.xlsx"

    # guardar archivo
    with open(path, "wb") as f:
        f.write(data)
    print(f"Excel generado: {path}")