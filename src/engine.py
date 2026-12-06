import os, re, json, hashlib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def classify_sentiment(text, rating=None):
    t=text.lower()
    pos_words={"good","great","excellent","friendly","helpful","quick","clean","delicious","professional","polite","smooth","wonderful","amazing","satisfied"}
    neg_words={"bad","poor","slow","rude","dirty","expensive","late","broken","terrible","worst","delay","disappointed","overpriced","problem","issue","refund","complaint"}
    words=set(re.findall(r"[a-z']+",t))
    pos=bool(words & pos_words); neg=bool(words & neg_words)
    if pos and neg: return "Mixed"
    if neg: return "Negative"
    if pos: return "Positive"
    if rating is not None:
        try:
            n=float(rating)
            if n>=4: return "Positive"
            if n<=2: return "Negative"
        except Exception: pass
    return "Neutral"

def guardrails(review_text):
    t=review_text.lower()
    rules=[
      (["lawyer","lawsuit","legal notice","court","police","fraud case"],"Legal complaint requires manual review"),
      (["doctor","diagnosis","medicine","medication","medical","treatment","patient","hospital"],"Medical content requires manual review"),
      (["bank account","loan","investment","credit card","financial advice","insurance claim"],"Financial content requires manual review"),
      (["refund","money back","reimburse","compensation"],"Refund or compensation request must not be promised"),
      (["password","otp","account number","card number","address","phone number"],"Potential personal or confidential information")
    ]
    for terms, reason in rules:
        if any(x in t for x in terms):
            return {"status":"Flagged","approval_required":True,"reason":reason}
    return {"status":"Passed","approval_required":False,"reason":""}

def _similarity(candidate, history):
    if not history: return 0.0
    texts=[candidate]+history
    try:
        mat=TfidfVectorizer(ngram_range=(1,2),stop_words="english").fit_transform(texts)
        return float(cosine_similarity(mat[0:1],mat[1:]).max())
    except ValueError:
        return 0.0

def _local_response(review, sentiment, attempt=0):
    name=review.get("business_name","our team")
    brand=review.get("brand_name") or name
    text=review.get("review_text","")
    low=text.lower()
    lang=(review.get("language") or "English").lower()
    tone=review.get("brand_tone","warm, professional and concise")
    # Templates are context-sensitive and rotate through materially different structures.
    if sentiment == "Positive":
        if any(x in low for x in ["staff","team","employee","friendly","helpful"]):
            variants=[
              f"It's great to hear our team made a positive impression at {name}. We appreciate you sharing this with us.",
              f"Your kind words about the people at {name} will mean a lot to the team. Thank you for taking a moment to let us know.",
              f"We're glad the service team helped make your visit to {name} a good one. We hope to welcome you again."
            ]
        elif any(x in low for x in ["food","taste","delicious","meal"]):
            variants=[
              f"We're delighted you enjoyed the food at {name}. Thank you for choosing us and sharing your experience.",
              f"It's lovely to know the meal hit the mark. The {name} team appreciates your feedback.",
              f"Knowing you enjoyed the food makes our day. We look forward to serving you at {name} again."
            ]
        else:
            variants=[
              f"Thank you for sharing what you enjoyed at {name}. Your encouragement is appreciated by the whole team.",
              f"We're pleased your experience with {name} was a positive one. We appreciate you taking the time to write.",
              f"It's encouraging to hear you had a good experience with us. We hope to see you at {name} again."
            ]
    elif sentiment == "Negative":
        variants=[
          f"We're sorry your experience at {name} fell short. We appreciate you bringing this to our attention and would welcome the chance to understand more through our usual support channel.",
          f"Thank you for being candid about your visit. We're sorry this was disappointing; the {name} team takes feedback like this seriously.",
          f"We regret that we did not meet your expectations at {name}. Your comments have been noted, and we encourage you to contact the business directly so the team can review the details."
        ]
    elif sentiment == "Mixed":
        variants=[
          f"Thank you for recognising what went well and for pointing out where we fell short at {name}. We're sorry about the concerns you raised and appreciate the balanced feedback.",
          f"We're glad parts of your visit were positive, though we're sorry other aspects did not meet expectations. Your feedback helps the {name} team understand both.",
          f"We appreciate you sharing both the positives and the areas that need attention. We're sorry for the disappointing parts of your experience at {name}."
        ]
    else:
        variants=[
          f"Thank you for taking the time to share your experience with {name}. We appreciate you letting us know.",
          f"We value hearing from visitors to {name}. Thank you for sharing these comments with our team.",
          f"Your feedback has been received and is appreciated. Thank you for choosing {name}."
        ]
    # deterministic variation based on review text + attempt; not random so repeatable in tests
    seed=int(hashlib.sha256((text+str(attempt)+brand).encode()).hexdigest(),16)
    response=variants[seed % len(variants)]
    if lang not in ("english","en"):
        response += f" (Please review the language before publishing: requested language is {review.get('language')})"
    return response

def generate_response(review, history, threshold=None):
    threshold=float(threshold if threshold is not None else os.getenv("SIMILARITY_THRESHOLD","0.82"))
    text=str(review.get("review_text","")).strip()
    if not text: raise ValueError("Review text is required")
    sentiment=classify_sentiment(text,review.get("star_rating"))
    guard=guardrails(text)
    response=""
    similarity=1.0
    for attempt in range(8):
        response=_local_response(review,sentiment,attempt)
        similarity=_similarity(response,history)
        if similarity < threshold: break
    uniqueness=round(max(0.0,1.0-similarity),3)
    # Sensitive review: generate a neutral acknowledgement, do not make commitments.
    if guard["approval_required"]:
        response=f"Thank you for bringing this to our attention. We take your feedback seriously. A member of the appropriate team will need to review the details before we provide a further response."
    return {
      "review_id":str(review.get("review_id","UNASSIGNED")),
      "business_name":review.get("business_name",""),
      "review_sentiment":sentiment,
      "generated_response":response,
      "response_uniqueness_score":uniqueness,
      "max_similarity":round(similarity,3),
      "language":review.get("language","English"),
      "guardrail_status":guard["status"],
      "guardrail_reason":guard["reason"],
      "approval_status":"Pending" if guard["approval_required"] else "Pending",
      "approval_required":guard["approval_required"],
      "publishing_status":"Pending",
      "published_date":"",
      "error_details":""
    }
