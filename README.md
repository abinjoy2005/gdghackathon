# Resilio Vanguard | AI-Powered Tactical Logistics
## Problem Statement
Global maritime and port logistics are plagued by real-time disruptions such as extreme weather, labor strikes, and mechanical failures. Existing logistics platforms are often reactive and siloed, failing to provide predictive, collaborative intelligence between vessels and shore-side authorities. This leads to massive operational inefficiencies and high-cost delays.
## Project Description
**Resilio Vanguard** is a professional tactical command center designed to optimize global shipping routes in real-time. By integrating 'human-in-the-loop' AI with high-fidelity vessel telemetry, it bridges the operational gap between Sailor Masters and Port Officers.
### Key Features:
- **Tactical Bridge HUD**: A high-fidelity dashboard for sailors featuring real-time vitals (Fuel, Provisions, Crew), SOS signaling, and an AI Autopilot simulation.
- **AI-Powered Dynamic Rerouting**: A custom Monte Carlo Tree Search (MCTS) engine that evaluates thousands of paths against live "Red Zone" incidents to suggest the safest and most efficient routes.
- **Global Risk Heatmap**: Real-time visualization of world-wide hazards and their impact on active shipping lanes.
- **Control Tower Orchestration**: Port Officer view for managing arrivals, berth approvals, and truck scheduling using Google OR-Tools.
## Google AI Usage
### Tools / Models Used
- **Gemini 1.5 Pro**: Utilized for generating the complex MCTS state-evaluation logic, refining tactical UI components, and optimizing backend data ingestion workflows.
- **Google OR-Tools**: Integrated to solve high-density vehicle routing and resource allocation problems at the port level.
- **Vanguard MCTS Engine**: A proprietary AI implementation that leverages Gemini's reasoning to calculate path "Advantages" (e.g., Risk Mitigation % and Estimated Time Saved).
### How Google AI Was Used
AI is the core engine of Resilio Vanguard. When a sailor reports an operational anomaly (e.g., an extreme storm or labor strike), the system triggers a **Gemini-enhanced MCTS simulation**. The AI evaluates thousands of alternative paths, weighting them against the severity of reported incidents and existing fuel/provision levels. It then presents human operators with an optimized reroute plan, quantified by "Advantages," enabling a collaborative, AI-assisted decision-making process.

## PROOF OF AI USAGE
<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/c0c3bf76-8e4f-41a8-8a83-dfe419a02ed3" />
## SCREENSHOTS
<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/873fdb84-eedb-4735-9ed4-af083e806762" />
<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/40cd3f0d-2fdc-40b3-aaf0-776ac2b963b7" />

## DEMO VEDIO
https://drive.google.com/file/d/1DWTHwAS3_MxkwLgMS1hxeOD48dcNBsk7/view?usp=drivesdk

## Installation Steps
### 1. Clone the Repository
```bash
git clone https://github.com/abinjoy2005/gdghackathon.git
cd gdghackathon
```
### 2. Install Backend Dependencies
Ensure you have Python 3.10+ installed.
```bash
pip install -r requirements.txt
```
### 3. Initialize the Tactical Database
Initializes the local SQLite database with professional maritime and hub data.
```bash
python backend/seed_data.py
```
### 4. Launch the Command Center
Starts the FastAPI application.
```bash
uvicorn backend.main:app --reload
```
