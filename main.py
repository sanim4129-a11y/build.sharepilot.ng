# app/main.py
import os
import logging
import threading
import uuid
import time
from typing import Optional, Dict, Any
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

# Load env file
load_dotenv()

# Logging
LOG_LEVEL = logging.INFO if os.getenv("VERBOSE", "false").lower() in ("true", "1", "yes") else logging.WARNING
logging.basicConfig(level=LOG_LEVEL, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# CrewAI primitives
from crewai import Agent, Task, Crew, Process

# Request schema
class RunRequest(BaseModel):
    user_request: str
    provider: Optional[str] = None
    model: Optional[str] = None

app = FastAPI(title="Autonomous Coding Crew API")

# Simple in-memory job store. For production use persistent DB / Redis.
jobs: Dict[str, Dict[str, Any]] = {}
jobs_lock = threading.Lock()


def load_llm(provider: str, model: str):
    """
    Create a LangChain-compatible LLM instance based on provider.
    Import provider modules lazily to avoid missing-import crashes if a provider wasn't installed.
    """
    provider = (provider or "").lower()
    
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=model, temperature=0.2)

    if provider in ("gemini", "google"):
        # Google GenAI integration
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model=model, temperature=0.2)

    if provider in ("claude", "anthropic"):
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=model, temperature=0.2)

    if provider == "deepseek":
        # DeepSeek: OpenAI-compatible endpoint
        from langchain_openai import ChatOpenAI
        base = os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com/v1")
        key = os.getenv("DEEPSEEK_API_KEY")
        return ChatOpenAI(
            model=model, 
            base_url=base,
            api_key=key,
            temperature=0.2
        )

    raise ValueError(f"Unsupported LLM provider '{provider}'.")


def build_coding_crew(llm, user_request: str):
    """
    Build Crew with three agents:
      - Architect: plans (no execution)
      - Developer: writes + executes code (allow_code_execution=True)
      - QA: runs tests and verifies (allow_code_execution=True)
    """
    verbose_flag = os.getenv("VERBOSE", "false").lower() in ("true", "1", "yes")

    architect = Agent(
        role="Software Architect",
        goal="Design a robust, efficient, and scalable solution for the user's request.",
        backstory="Experienced architect who writes clear implementation plans.",
        llm=llm,
        allow_code_execution=False,
        verbose=verbose_flag,
        max_iter=3,
    )

    developer = Agent(
        role="Senior Python Developer",
        goal="Implement the plan in clean, tested Python. Run tests and fix issues until green.",
        backstory="Writes production-quality Python and executes tests autonomously.",
        llm=llm,
        allow_code_execution=True,    # IMPORTANT: allow execution so it can run code
        verbose=verbose_flag,
        max_iter=8,
    )

    qa = Agent(
        role="QA Engineer",
        goal="Generate and run tests, validate behavior, report final verified code.",
        backstory="Writes comprehensive unit tests and verifies correctness.",
        llm=llm,
        allow_code_execution=True,    # IMPORTANT: allow execution so it can run tests
        verbose=verbose_flag,
        max_iter=4,
    )

    task_plan = Task(
        description=(
            "Analyze the user's request: '{user_request}'. "
            "Produce a detailed Design and Implementation Plan in Markdown, including functions, classes, "
            "data structures, and dependencies required."
        ).format(user_request=user_request),
        agent=architect,
        expected_output="Markdown plan",
    )

    task_develop = Task(
        description=(
            "Based on the Design and Implementation Plan, write a single Python file containing the full implementation. "
            "Wrap the code in a single ```python ... ``` block. Ensure code is ready to be executed and includes unit tests."
        ),
        agent=developer,
        context=[task_plan],
        expected_output="Python file as a code block",
    )

    task_verify = Task(
        description=(
            "Run and validate the Python code produced by the Developer. Create and run unit tests, report test results and any fixes made. "
            "Produce a final Markdown report containing Verified Code, Test Cases, and Test Results."
        ),
        agent=qa,
        context=[task_develop],
        expected_output="Verified Markdown report",
    )

    crew = Crew(
        agents=[architect, developer, qa],
        tasks=[task_plan, task_develop, task_verify],
        process=Process.sequential,
        verbose=verbose_flag,
    )
    return crew


def run_crew_job(job_id: str, user_request: str, provider: str, model: str):
    """
    Runs the crew.kickoff() synchronously in a background thread.
    Stores status/result in the jobs dict.
    """
    logger.info("Job %s starting (provider=%s model=%s).", job_id, provider, model)
    with jobs_lock:
        jobs[job_id]["status"] = "running"
        jobs[job_id]["started_at"] = time.time()

    try:
        llm = load_llm(provider, model)
    except Exception as e:
        logger.exception("Failed to instantiate LLM for job %s", job_id)
        with jobs_lock:
            jobs[job_id]["status"] = "error"
            jobs[job_id]["error"] = f"LLM init error: {str(e)}"
        return

    crew = build_coding_crew(llm, user_request)

    try:
        # kickoff may be long-running; it will execute Developer/QA code using CrewAI sandbox
        result = crew.kickoff()
        out = str(result)
        with jobs_lock:
            jobs[job_id]["status"] = "completed"
            jobs[job_id]["result"] = out
            jobs[job_id]["finished_at"] = time.time()
        logger.info("Job %s completed.", job_id)

    except Exception as e:
        logger.exception("Job %s failed during kickoff.", job_id)
        with jobs_lock:
            jobs[job_id]["status"] = "error"
            jobs[job_id]["error"] = f"Execution error: {str(e)}"
            jobs[job_id]["finished_at"] = time.time()


@app.post("/run", status_code=202)
def submit_job(req: RunRequest):
    """
    Submit an autonomous coding job.
    Returns a job_id. Use /status/{job_id} and /result/{job_id} to poll.
    """
    if not req.user_request or not req.user_request.strip():
        raise HTTPException(status_code=400, detail="user_request is required")

    provider = (req.provider or os.getenv("LLM_PROVIDER", "openai")).lower()
    model = req.model or os.getenv("LLM_MODEL", "gpt-4")

    job_id = str(uuid.uuid4())
    with jobs_lock:
        jobs[job_id] = {
            "id": job_id,
            "status": "queued",
            "created_at": time.time(),
            "user_request": req.user_request,
            "provider": provider,
            "model": model,
        }

    # start background thread
    thread = threading.Thread(
        target=run_crew_job, 
        args=(job_id, req.user_request, provider, model), 
        daemon=True
    )
    thread.start()

    return {"job_id": job_id, "status": "queued"}


@app.get("/status/{job_id}")
def get_status(job_id: str):
    with jobs_lock:
        job = jobs.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="job not found")
        # shallow copy to avoid mutating shared dict
        return {
            "job_id": job_id,
            "status": job.get("status"),
            "created_at": job.get("created_at"),
            "started_at": job.get("started_at"),
            "finished_at": job.get("finished_at"),
            "error": job.get("error"),
        }


@app.get("/result/{job_id}")
def get_result(job_id: str):
    with jobs_lock:
        job = jobs.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="job not found")
        if job.get("status") == "completed":
            return {"job_id": job_id, "result": job.get("result")}
        if job.get("status") == "error":
            return {"job_id": job_id, "error": job.get("error")}
        return {"job_id": job_id, "status": job.get("status")}


@app.get("/")
def root():
    return {"status": "ready", "info": "POST /run with JSON {user_request, provider?, model?} -> returns job_id"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "timestamp": time.time()}