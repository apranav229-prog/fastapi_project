# Social Feed App
A full-stack media sharing application built with a FastAPI backend and an interactive Streamlit frontend that securely uploads, manages, and renders social posts.
## Introduction
Social Feed App is a lightweight, full-stack application designed to run an independent media-sharing workspace entirely on your own device. It integrates a secure, token-based user account system with a real-time global activity timeline that handles both photos and video updates. By coupling a high-performance asynchronous REST API running on port 8080 with a clean, client-side Streamlit web dashboard, the tool allows users to register profiles, authenticate seamlessly via JWT, stream media directly to cloud storage, and manage their own content streams without complex external cloud requirements.
## How it Works
Decoupled JWT Authentication — User sessions are completely managed using fastapi_users on the backend. When a user inputs their credentials into the Streamlit client panel, the app coordinates a secure POST request to exchange those details for an encrypted JSON Web Token (JWT). The frontend stores this token locally inside its internal session memory block (st.session_state.token) to authenticate subsequent data operations.

Dynamic Ingestion & Cloud Storage Pipelines — When publishing text and media, the frontend reads the underlying file bytes and streams them across a multi-part form request. The FastAPI server intercepts the chunked stream, caches the payload safely inside a structured temporary local folder path, and pushes the binary safely to an ImageKit cloud target bucket before dropping the local temporary cache footprint to maintain cleanliness.

Optimized Client-Side State Memory — To ensure smooth scrolling through global photo and video timelines, the Streamlit client implements a custom network caching wrapper (@st.cache_data) with a brief 15-second time-to-live (TTL). This drastically minimizes recurrent backend roundtrips. The app explicitly forces a structural cache validation wipe (st.cache_data.clear()) instantly whenever a user successfully publishes a new post or drops an existing element, keeping the feed perfectly accurate.

## Why I Built This
Honestly, I wanted to build a simple, responsive photo and video-sharing workspace where I could handle multipart form assets without locking up the user interface. I kept running into problems where handling file streams across multiple network points would freeze or fail, and I wanted a reliable way to connect a clean visual application interface to an active, asynchronous relational database engine.

Building this project allowed me to understand exactly how authentication headers function when passing between separate software tiers. I got to design a unified database ecosystem where post deletions are strictly locked behind verification checks, allowing the UI to cross-examine current profile references and determine true asset ownership (is_owner). Seeing the entire lifecycle work—from selecting an MP4 file on a dashboard to viewing it stream directly out of a secure database feed—was an awesome look at full-stack assembly.
## Project Structure            
``` bash
social_feed_app/

├── app/
│   ├── __init__.py
│   ├── db.py               asynchronous database configuration, models for User and Post
│   ├── schema.py           Pydantic verification validation definitions
│   ├── users.py            FastAPI-Users registration mechanics and token handlers
│   └── images.py           ImageKit API client setup
├── backend_main.py         the core FastAPI REST engine hosting routers and storage utilities
└── app_frontend.py         the Streamlit visual web cockpit managing UI views and state configurations
```
## Setup,Uage And Requirments
1. Python 3.10+

2. ImageKit Account API Credentials

3. uv (package manager)
### Installation
```
uv init social_feed_app
cd social_feed_app
uv add fastapi uvicorn sqlalchemy asyncpg fastapi-users[sqlalchemy] imagekitio streamlit requests
```
## Running the Tool
Terminal 1: FastAPI Server Node
```
uv run uvicorn backend_main:app --host 127.0.0.1 --port 8080 --reload
```
Terminal 2: Streamlit Interface
```
uv run streamlit run app_frontend.py
```
## Operational Notes
Ensure your network port mapping configurations align accurately; the backend application server must explicitly occupy port 8080 to successfully accept connections initiated by the frontend's base environment requests.

The interface leverages specialized responsive layouts (st.columns) to separate text information from the structural control buttons, ensuring a clean and legible interface.

Deletion icons (🗑️) are rendered dynamically using conditional ownership evaluations (is_owner). If a post belongs to a different account ID, the deletion mechanism is completely omitted from their client dashboard.

The cache layer functions transparently without visual loading indicators (show_spinner=False), enabling quiet network calculations while maintaining snappy dashboard interactions.