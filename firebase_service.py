import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime

cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)

db = firestore.client()

def save_chat(query, response, intent):
    try:
        db.collection("chats").add({
            "query": query,
            "response": response,
            "intent": intent,
            "timestamp": firestore.SERVER_TIMESTAMP
        })
        print("Chat saved")
    except Exception as e:
        print("Error:", e)

def get_recent_queries():
    try:
        docs = db.collection("chats") \
                 .order_by("timestamp", direction=firestore.Query.DESCENDING) \
                 .limit(3).stream()

        queries = []
        for doc in docs:
            queries.append(doc.to_dict().get("query"))

        return queries
    except Exception as e:
        print("Error:", e)
        return []