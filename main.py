# one.py
import os
import uuid
import json
from datetime import datetime
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import stripe
from dotenv import load_dotenv
import traceback

import firebase_admin
from firebase_admin import credentials, firestore

from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi import Depends
import secrets

# -------------------------
# Load environment variables
# -------------------------
load_dotenv()
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY")
MAPTILER_KEY = os.getenv("MAPTILER_KEY")
MAPTILER_MAP_ID = os.getenv("MAPTILER_MAP_ID")
BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000")
FIREBASE_CREDENTIALS_JSON = os.getenv("FIREBASE_CREDENTIALS_JSON")

if not STRIPE_SECRET_KEY:
    raise ValueError("STRIPE_SECRET_KEY not set in .env")

stripe.api_key = STRIPE_SECRET_KEY

# -------------------------
# Initialize Firebase
# -------------------------
cred_dict = json.loads(FIREBASE_CREDENTIALS_JSON)
cred = credentials.Certificate(cred_dict)
firebase_admin.initialize_app(cred)
db = firestore.client()
orders_collection = db.collection("orders")

# -------------------------
# FastAPI app
# -------------------------
app = FastAPI(title="Map Poster Full App (Firestore)")

# Templates directory
templates = Jinja2Templates(directory="templates")

# -------------------------
# Pydantic schemas
# -------------------------
class Center(BaseModel):
    lat: float
    lng: float

class Bounds(BaseModel):
    south: float
    west: float
    north: float
    east: float

class OrderCreate(BaseModel):
    localisation: str
    mapStyle: str
    size: str
    line1: str | None = None
    line2: str | None = None
    zoom: float
    center: Center
    bounds: Bounds

# -------------------------
# Serve frontend HTML
# -------------------------
@app.get("/", response_class=HTMLResponse)
def get_form(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "MAPTILER_KEY": MAPTILER_KEY, "MAPTILER_MAP_ID": MAPTILER_MAP_ID})

# -------------------------
# Create order
# -------------------------
@app.post("/order/create")
def create_order(payload: OrderCreate):
    try:
        order_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()

        order_data = {
            "id": order_id,
            "localisation": payload.localisation,
            "mapStyle": payload.mapStyle,
            "size": payload.size,
            "line1": payload.line1,
            "line2": payload.line2,
            "zoom": payload.zoom,
            "center": payload.center.dict(),
            "bounds": payload.bounds.dict(),
            "status": "PENDING_PAYMENT",
            "created": now,
            "status_pending": now,
            "status_success": None,
            "status_completed": None
        }

        # Save to Firebase Firestore
        orders_collection.document(order_id).set(order_data)

        # Create Stripe session
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            mode="payment",
            shipping_address_collection={"allowed_countries": ["GB"]},
            phone_number_collection={"enabled": True},
            line_items=[{
                "price_data": {
                    "currency": "usd",
                    "product_data": {"name": f"Map Poster – {payload.size}"},
                    "unit_amount": 5000
                },
                "quantity": 1
            }],
            success_url=f"{BASE_URL}/success?order_id={order_id}",
            cancel_url=f"{BASE_URL}/cancel?order_id={order_id}",
            metadata={"order_id": order_id},
            payment_intent_data={
                "metadata": {"order_id": order_id}
            },
        )

        return {"order_id": order_id, "checkout_url": session.url}

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# -------------------------
# Payment success
# -------------------------
@app.get("/success", response_class=HTMLResponse)
def payment_success(request: Request, order_id: str):
    try:
        doc_ref = orders_collection.document(order_id)
        doc = doc_ref.get()
        if not doc.exists:
            return HTMLResponse(f"<h1>Order not found: {order_id}</h1>", status_code=404)

        order_data = doc.to_dict()
        now = datetime.utcnow().isoformat()
        order_data["status"] = "PAID"
        order_data["status_success"] = now

        # Update Firestore document
        doc_ref.update(order_data)

        return templates.TemplateResponse("success.html", {"request": request, "order": order_data})

    except Exception as e:
        traceback.print_exc()
        return HTMLResponse(f"<h1>Error: {str(e)}</h1>", status_code=500)


security = HTTPBasic()

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")

def authenticate(credentials: HTTPBasicCredentials = Depends(security)):
    correct_username = secrets.compare_digest(
        credentials.username, ADMIN_USERNAME
    )
    correct_password = secrets.compare_digest(
        credentials.password, ADMIN_PASSWORD
    )

    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Basic"},
        )


@app.get("/orders", response_class=HTMLResponse)
def list_orders(user=Depends(authenticate)):
    try:
        docs = orders_collection.stream()
        all_orders = [doc.to_dict() for doc in docs]

        table_rows = ""

        for order in all_orders:
            # Safely get lat/lng/zoom
            center = order.get("center", {})
            lat = center.get("lat")
            lng = center.get("lng")
            zoom = order.get("zoom", 12)

            map_link = ""
            if lat is not None and lng is not None:
                map_url = f"{BASE_URL}/order_map?lat={lat}&lng={lng}&zoom={zoom}"
                map_link = f'<a href="{map_url}" target="_blank">🗺 View Map</a>'

            table_rows += f"""
            <tr>
                <td>{order.get('id')}</td>
                <td>{order.get('localisation')}</td>
                <td>{order.get('size')}</td>
                <td>{order.get('status')}</td>
                <td>{order.get('created')}</td>
                <td>{order.get('status_pending')}</td>
                <td>{order.get('status_success')}</td>
                <td>{order.get('status_completed')}</td>
                <td>{map_link}</td>
            </tr>
            """

        html = f"""
        <html>
        <head>
            <title>Orders</title>
            <style>
                body {{ font-family: sans-serif; padding:20px; background:#f7f7f7; }}
                table {{ border-collapse: collapse; width:100%; }}
                th, td {{ border:1px solid #ccc; padding:8px; text-align:center; }}
                th {{ background:#0078d7; color:white; }}
                tr:nth-child(even) {{ background:#ffffff; }}
                a {{ text-decoration:none; font-weight:bold; }}
            </style>
        </head>
        <body>
            <h2>All Orders</h2>
            <table>
                <tr>
                    <th>ID</th>
                    <th>Localisation</th>
                    <th>Size</th>
                    <th>Status</th>
                    <th>Created</th>
                    <th>Pending</th>
                    <th>Success</th>
                    <th>Completed</th>
                    <th>Map</th>
                </tr>
                {table_rows}
            </table>
        </body>
        </html>
        """

        return HTMLResponse(html)

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/order_map", response_class=HTMLResponse)
def show_map(lat: float, lng: float, zoom: int = 12, user=Depends(authenticate)):
    """
    Display a MapTiler map centered at (lat, lng) with zoom level.
    Example: /order_map?lat=22.3193&lng=114.1694&zoom=12
    """
    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>3D Map Generator</title>
<link href="https://cdn.maptiler.com/maptiler-sdk-js/v2.3.0/maptiler-sdk.css" rel="stylesheet" />
<script src="https://cdn.maptiler.com/maptiler-sdk-js/v2.3.0/maptiler-sdk.umd.js"></script>
<style>
body { font-family: "Segoe UI", sans-serif; background:#f0f0f0; display:flex; justify-content:center; align-items:center; height:100vh; }
form { background:white; padding:20px; border-radius:16px; box-shadow:0 3px 20px rgba(0,0,0,0.2); width:440px; text-align:center; }
#map-container { border:24px solid #000000; margin-bottom:10px; position:relative; background:white; }
#map { height:320px; width:100%; border-radius:6px; }
input, select, button { width:100%; padding:10px; margin-top:8px; border-radius:8px; border:1px solid #ccc; font-size:14px; }
button { background:#0078d7; color:white; border:none; cursor:pointer; }
button:hover { background:#005ea6; }
h3 { margin-bottom:10px; }
</style>
</head>
<body>
<button type="button" onclick="searchLocation()">🔍 Search</button>
<div id="map-container"><div id="map"></div></div>
</body>
</html>
"""
    #return HTMLResponse(html_content.replace("<MAPTILER_MAP_ID>", MAPTILER_MAP_ID).replace("<MAPTILER_KEY>", MAPTILER_KEY).replace("<lat>", lat).replace("<lng>", lng).replace("<zoom>", zoom))
    return HTMLResponse(html_content.replace("<MAPTILER_MAP_ID>", MAPTILER_MAP_ID).replace("<MAPTILER_KEY>", MAPTILER_KEY).replace("<lat>", str(lat)).replace("<lng>", str(lng)).replace("<zoom>", str(zoom))                               )
