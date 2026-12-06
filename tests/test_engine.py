from src.engine import classify_sentiment, generate_response, guardrails

def test_mixed_sentiment():
    assert classify_sentiment("Food was great but service was slow") == "Mixed"

def test_sensitive_refund_flagged():
    assert guardrails("I want a refund immediately")["approval_required"] is True

def test_generates_response():
    d={"review_id":"R1","business_name":"Cafe One","brand_name":"Cafe Group","review_text":"The staff were friendly and helpful","star_rating":5}
    r=generate_response(d,[])
    assert r["generated_response"]
    assert r["publishing_status"] == "Pending"

