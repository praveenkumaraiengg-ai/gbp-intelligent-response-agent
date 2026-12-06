# GBP Intelligent Review Auto-Response Generation Agent

Assignment 4 from the ProManage GBP assessment. This prototype generates contextual review replies, checks response similarity against brand/store history, applies safety guardrails and records approval status.

## Features
- Positive, negative, neutral and mixed review handling.
- Store and brand context, tone and language fields.
- TF-IDF n-gram cosine similarity against historical replies, with configurable threshold and regeneration attempts.
- Sensitive-content guardrails for legal, medical, financial, refund and personal-information scenarios.
- Pending human approval and approval/rejection workflow.
- Bulk Excel input/output, SQLite history, Streamlit UI and FastAPI endpoints.
- No OpenAI API key required.

## Important model limitation
The default generator is a local, context-aware rule/template engine. It is a functional offline prototype, not a generative LLM. The uniqueness mechanism uses TF-IDF cosine similarity rather than semantic embeddings, so it may miss paraphrase-level similarity. The code is structured so a local Ollama model or a hosted LLM can be added later.

The language field is retained in the output; the offline generator does not perform reliable Tamil/Hindi translation. It flags non-English requests for human language review rather than pretending to translate them.

## Setup
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Run UI
```bash
streamlit run streamlit_app.py
```

## Run API
```bash
uvicorn api:app --reload
```
- `GET /health`
- `POST /generate`
- `GET /responses`
- `POST /responses/{row_id}/approval?status=Approved`
- `POST /generate-excel` multipart Excel input.

## Excel input
Required: `Review Text`. Optional: `Review ID`, `Business Name`, `Brand Name`, `Business Category`, `Star Rating`, `Reviewer Name`, `Review Date`, `Language`, `Brand Tone`.

Output fields include sentiment, generated response, uniqueness score, language, guardrail status/reason, approval status, publishing status and error details.

## Google Business Profile publishing
The assessment asks for GBP reply integration wherever API permissions allow. This prototype deliberately does not claim to publish replies. Live publishing requires an eligible Google Business Profile, OAuth consent, project/API enablement and account/location permissions. The approval queue and publishing status are implemented as a safe pre-publishing workflow.

