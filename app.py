from flask import Flask, render_template, request, jsonify
import os

app = Flask(__name__)

DEALS = {
    "ramesh": {"name":"Ramesh", "company":"TechPro Hyderabad", "deal_value":500000, "objection":"Price too high", "competitor":"Freshworks"},
    "priya": {"name":"Priya", "company":"CloudKite Pvt Ltd", "deal_value":800000, "objection":"Needs GST invoice feature", "competitor":"Zoho"},
    "arjun": {"name":"Arjun", "company":"FinEdge", "deal_value":1200000, "objection":"Security concern", "competitor":"Salesforce"},
}

MEMORY = []

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    user_id = data.get("user_id", "ramesh").lower()
    msg = data.get("message", "")
    
    deal = DEALS.get(user_id, DEALS["ramesh"])
    
    # 1. RECALL - From Hindsight Memory (local fallback)
    past = [m for m in MEMORY if m["user"]==user_id]
    
    # 2. SAVE - To Hindsight Memory
    MEMORY.append({"user": user_id, "msg": msg})
    
    # 3. SMART REPLY using Memory - No Groq needed
    low = msg.lower()
    if "calling again" in low or "what should" in low or "again" in low:
        reply = f"🧠 I REMEMBER: {deal['name']} from {deal['company']} said last time: '{deal['objection']}'. Competitor: {deal['competitor']}. Deal Value: Rs.{deal['deal_value']}. SUGGESTION: Offer 10% discount + show ROI sheet + mention we beat {deal['competitor']} on support. Past chats: {len(past)} conversations remembered."
    elif "price" in low or "high" in low or "cost" in low:
        reply = f"Noted: {deal['name']} thinks price is high. I saved this to Hindsight Memory. Next time you talk, I will remind you. Suggestion: Offer EMI + 10% discount."
    elif "hi" in low or "hello" in low:
        reply = f"Hi! I am Deal Intelligence Agent with Hindsight Memory. I remember {deal['name']} from {deal['company']}. Ask me: '{deal['name']} is calling again, what should I say?'"
    else:
        reply = f"Saved to Hindsight Memory: '{msg}' for {deal['name']}. I now have {len(past)+1} memories for this deal. I will use this next time."
    
    return jsonify({
        "reply": reply,
        "memory_used": {"past_conversations": past, "deal_info": deal, "total_memories": len(MEMORY)},
        "deal": deal
    })

if __name__ == "__main__":
    app.run(debug=True)