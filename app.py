from flask import Flask, request, jsonify
from flask_cors import CORS
import firebase_admin
from firebase_admin import credentials, firestore
import requests
import datetime

app = Flask(__name__)
CORS(app)

# Firebase setup
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

IMGBB_API_KEY = "755fe514b66527084c68803ea0aea374"

def upload_to_imgbb(image_file):
    response = requests.post(
        "https://api.imgbb.com/1/upload",
        params={"key": IMGBB_API_KEY},
        files={"image": image_file}
    )
    data = response.json()
    if data["success"]:
        return data["data"]["url"]
    return None

@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "Pothole server is running!"})

@app.route("/upload", methods=["POST"])
def upload_pothole():
    try:
        lat = float(request.form.get("latitude"))
        lng = float(request.form.get("longitude"))
        severity = request.form.get("severity", "medium")
        location = request.form.get("location_name", "Unknown")

        image_url = None
        if "image" in request.files:
            image_file = request.files["image"].read()
            image_url = upload_to_imgbb(image_file)

        # Save to Firestore
        doc = {
            "latitude": lat,
            "longitude": lng,
            "severity": severity,
            "location_name": location,
            "image_url": image_url or "",
            "detected_at": datetime.datetime.utcnow().isoformat()
        }
        db.collection("potholes").add(doc)

        return jsonify({"success": True, "image_url": image_url}), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/potholes", methods=["GET"])
def get_potholes():
    docs = db.collection("potholes").stream()
    potholes = []
    for doc in docs:
        d = doc.to_dict()
        d["id"] = doc.id
        potholes.append(d)
    return jsonify(potholes), 200

if __name__ == "__main__":
    app.run(debug=True)