# Here4U

Here4U is a Web/PWA system for real-time matching between people requesting help and suitable volunteers.

The system was developed as a final project in the Department of Computer Science at Sapir Academic College.

## Project Description

Here4U allows help requesters to open requests, volunteers to update their availability and location, and an admin to manage requests and assign volunteers.

The system includes an AI-based matching engine that ranks volunteers according to a match score and displays the Top 3 recommended volunteers for each help request.

## Main Roles

- Help Requester - opens a new help request.
- Volunteer - updates location and views relevant requests.
- Admin - monitors requests, views AI recommendations and assigns volunteers.

## Technologies

### Frontend

- React
- Vite
- CSS
- PWA support

### Backend

- Python
- FastAPI
- Uvicorn

### Database

- Firebase Firestore

### AI / Machine Learning

- pandas
- scikit-learn
- Decision Tree
- Random Forest
- XGBoost
- joblib

## Main Features

- Create help requests
- Save requests in Firestore
- Update volunteer location
- Calculate distance using the Haversine formula
- Generate AI-based match scores
- Display Top 3 recommended volunteers
- Manual volunteer assignment
- Automatic assignment
- Update request status
- Admin filtering by help type, location and recent requests

## Project Structure

```text
Here4U
├── README.md
├── backend
│   └── backend_fastapi
│       ├── app
│       │   ├── main.py
│       │   ├── ai_utils.py
│       │   └── match_model.pkl
│       ├── requirements.txt
│       └── .env.example
├── frontend
│   ├── src
│   │   ├── api
│   │   │   ├── config.js
│   │   │   └── helpRequests.js
│   │   ├── components
│   │   └── pages
│   │       ├── Admin.jsx
│   │       ├── Login.jsx
│   │       ├── NeedHelp.jsx
│   │       ├── Volunteer.jsx
│   │       └── Welcome.jsx
│   ├── public
│   │   ├── icon-512.png
│   │   └── manifest.webmanifest
│   ├── package.json
│   ├── package-lock.json
│   └── .env.example
├── train_model.py
├── visualize_results.py
├── compare_models_for_presentation.py
├── historical_matches_raw.csv
├── historical_matches_features.csv
└── model_comparison_results.csv
```

## Prerequisites

Before running the project, make sure the following are installed:

- Python 3.10+
- Node.js and npm
- Git
- Firebase project and local Firebase credentials
- Cloudflare Tunnel only for mobile demo over HTTPS

## Backend Setup

Open a terminal from the project root:

```bash
cd backend/backend_fastapi
```

Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the backend:

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Backend URL:

```text
http://127.0.0.1:8000
```

Health check:

```text
http://127.0.0.1:8000/health
```

## Frontend Setup

Open another terminal from the project root:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Run the frontend:

```bash
npm run dev -- --host 0.0.0.0
```

Frontend URL:

```text
http://localhost:5173
```

## Environment and Secrets

Sensitive files are not included in this repository.

The following files and folders are ignored and should remain local:

- `.env`
- Firebase credentials
- `secrets/`
- `.venv/`
- `node_modules/`

These files may contain passwords, API keys, private credentials or local development files.

Instead of uploading a real `.env` file, the project includes an example file:

```text
backend/backend_fastapi/.env.example
```

This file describes the required configuration variables without exposing real sensitive information.

## Mobile Demo

For mobile testing, Cloudflare Tunnel can be used to expose the local frontend and backend over HTTPS.

Backend tunnel:

```bash
cloudflared tunnel --url http://localhost:8000
```

Frontend tunnel:

```bash
cloudflared tunnel --url http://localhost:5173
```

After creating the tunnels, the frontend should use the HTTPS backend tunnel URL when opened from a mobile device.

## Authors

Noy Peled  
Tamir Krisi
