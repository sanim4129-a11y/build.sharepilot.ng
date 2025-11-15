# Autonomous Coding Crew (CrewAI) - Docker Compose

## Pre-requisites
- Docker & docker-compose installed on host
- You should run this on a trusted host (docker.sock will be mounted into the API container).
- Copy `.env.example` -> `.env` and fill API keys.

## 1) Build and start services
docker-compose up --build -d

This starts two services:
- `sandbox`: the CrewAI sandbox (isolated execution environment)
- `api`: the FastAPI application that accepts jobs

## 2) Submit a job
curl -X POST "http://localhost:3000/run" -H "Content-Type: application/json" -d \
  '{"user_request":"Write a function that filters prime numbers from a list and include unit tests.", "provider":"openai", "model":"gpt-4.1-mini"}'

The response will include `job_id`.

## 3) Poll status/result
curl http://localhost:3000/status/<job_id>
curl http://localhost:3000/result/<job_id>

## Security note
Mounting docker.sock allows the container to control the host Docker daemon. Only run on hosts you control. For hardened production, run the sandbox in a different host/VM and control it through an API gateway or use constrained orchestration.

Below is the updated documentation specifically for Ubuntu Linux 24.04 LTS deployment, including the correct commands, dependencies, security notes, and additional steps required on a fresh Ubuntu server.

🚀 Autonomous Coding CrewAI – Ubuntu 24.04 Deployment Guide

(Docker + Docker Compose + CrewAI Sandbox + FastAPI API)

This guide is optimized for production or VPS deployment on Ubuntu 24.04.

✅ 1. Install Dependencies (Ubuntu 24.04)
Update the system
sudo apt update && sudo apt upgrade -y

Install Docker Engine
sudo apt install -y docker.io
sudo systemctl enable --now docker

Add your user to docker group

(Otherwise docker-compose will require sudo)

sudo usermod -aG docker $USER


Log out & log back in.

Install Docker Compose Plugin

Ubuntu 24 has docker compose built-in, but install this to be safe:

sudo apt install docker-compose-plugin -y


Check:

docker compose version

✅ 2. Create Your Project Folder
mkdir crewai-autonomous
cd crewai-autonomous


Put inside:

docker-compose.yml

Dockerfile

main.py (FastAPI)

agents.py (CrewAI logic)

.env (API keys)

README-UBUNTU.md (this file)

✅ 3. Copy This Updated README for Ubuntu

Save this file as:

README-UBUNTU.md

📘 Autonomous Coding Crew (CrewAI) – Ubuntu 24.04 Deployment Guide
Pre-requisites

You must have:

✔ Docker Engine
✔ Docker Compose Plugin
✔ API keys in .env

To set environment variables:

cp .env.example .env
nano .env


Example .env:

OPENAI_API_KEY=your_key
ANTHROPIC_API_KEY=your_key
GOOGLE_API_KEY=your_key
DEEPSEEK_API_KEY=your_key

🛠 4. Start Services (Ubuntu)
docker compose up --build -d


This launches:

1) sandbox

CrewAI secure execution container

Runs Python code written by agents

Isolated / no internet

2) api

FastAPI service

Receives user requests

Uses CrewAI + your selected LLM

Check running services:

docker compose ps

🚀 5. Sending a Job Request

Run from any terminal:

curl -X POST "http://localhost:3000/run" \
  -H "Content-Type: application/json" \
  -d '{"user_request":"Write a function that filters prime numbers from a list and include unit tests.", "provider":"openai", "model":"gpt-4.1-mini"}'


This returns:

{
  "job_id": "e14f7c1b-2b27-4bdc-a9e8-1c0442e85fc0"
}

📊 6. Poll Job Status
curl http://localhost:3000/status/<job_id>


Example output:

{
  "job_id": "e14f7c1b-2b27-4bdc-a9e8-1c0442e85fc0",
  "status": "running"
}

📄 7. Get the Final Result
curl http://localhost:3000/result/<job_id>


Returns the final verified report produced by:

Architect Agent

Developer Agent

QA Agent

🔐 Security Notes (Ubuntu Production)
❗ WARNING — docker.sock mount

Your API container gets access to Docker:

- /var/run/docker.sock:/var/run/docker.sock


This is required for CrewAI code execution, BUT:

⚠ Only deploy on a server YOU fully control.
⚠ Never deploy in shared hosting.
⚠ Do not expose API publicly without authentication.

For safer enterprise deployment:

✔ Run sandbox on another VM
✔ Use a remote execution microservice
✔ Use Traefik + API key authentication
✔ Use namespaces / cgroups to isolate API container

🧪 8. Useful Ubuntu Commands
Restart everything
docker compose down && docker compose up -d

View sandbox logs
docker logs crewai-sandbox -f

View API logs
docker logs crewai-api -f

Stop services
docker compose down

🎯 9. Deployment Complete

Your CrewAI autonomous coding system is now running on Ubuntu 24.04 with:

FastAPI

Multi-provider LLM support (OpenAI, Gemini, Claude, DeepSeek)

Autonomous agents with real code execution

Docker sandbox

Job queue with persistent storage

✅ If you want:

👉 "Upload the entire folder structure and I’ll generate the system for you"
👉 "Add Traefik reverse proxy and HTTPS (Let's Encrypt)"
👉 "Add API key authentication for security"

Just tell me!