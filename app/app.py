from fastapi import FastAPI, UploadFile, File, HTTPException, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, HTMLResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Union
import os
import shutil
import uuid
import json
from pathlib import Path
from datetime import datetime
from .pdf_processor import process_pdf_to_json
import fitz  # PyMuPDF

app = FastAPI(title="PDF to JSON AI API")

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup templates and static files
BASE_DIR = Path(__file__).resolve().parent

# Create templates directory if it doesn't exist
templates_dir = BASE_DIR / "templates"
templates_dir.mkdir(exist_ok=True)
templates = Jinja2Templates(directory=str(templates_dir))

# Create static directory if it doesn't exist
static_dir = BASE_DIR / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Create uploads directory if it doesn't exist
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# In-memory storage for processed documents
processed_docs = {}

class ProcessedDocument(BaseModel):
    id: str
    filename: str
    upload_time: str
    metadata: Dict[str, Any]
    page_count: int
    question_count: int
    topics: List[str]
    status: str = Field("processing", description="Status of document processing")

def process_uploaded_file(file_path: str, filename: str) -> Dict[str, Any]:
    """Process uploaded file (PDF or JSON) and return structured data with questions."""
    try:
        if filename.lower().endswith('.json'):
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return {
                    "status": "completed",
                    "questions": data.get("questions", []),
                    "metadata": data.get("metadata", {"title": filename})
                }
        elif filename.lower().endswith('.pdf'):
            # Process PDF and generate questions
            result = process_pdf_to_json(file_path)
            return {
                "status": "completed",
                "questions": result.get("questions", {}),
                "metadata": result.get("metadata", {}),
                "structure": result.get("structure", {})
            }
        else:
            raise ValueError("Unsupported file format")
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }

def process_pdf(pdf_path: str) -> Dict[str, Any]:
    """Process PDF and return structured data with questions."""
    doc = fitz.open(pdf_path)
    output = {
        "metadata": {
            "title": doc.metadata.get("title", ""),
            "author": doc.metadata.get("author", ""),
            "subject": doc.metadata.get("subject", ""),
            "creator": doc.metadata.get("creator", ""),
            "producer": doc.metadata.get("producer", ""),
            "creation_date": doc.metadata.get("creationDate", ""),
            "modification_date": doc.metadata.get("modDate", ""),
            "page_count": len(doc),
            "file_size": f"{os.path.getsize(pdf_path) / 1024 / 1024:.2f}MB",
            "language": "en"
        },
        "table_of_contents": [],
        "pages": [],
        "sections": [],
        "figures": [],
        "tables": [],
        "questions": generate_sample_questions()  # Replace with actual question generation
    }

    # Process pages
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        page_dict = {
            "page_number": page_num + 1,
            "dimensions": {
                "width": page.rect.width,
                "height": page.rect.height,
                "unit": "points"
            },
            "content": [],
            "images": []
        }
        output["pages"].append(page_dict)

    doc.close()
    return output

def generate_sample_questions() -> List[Dict[str, Any]]:
    """Generate sample questions (replace with actual LLM integration)"""
    return [
        {
            "question": "What is the main topic of this document?",
            "answer": "The document appears to be about PDF processing and analysis.",
            "page": 1,
            "topic": "Introduction",
            "difficulty": "easy"
        },
        {
            "question": "How many pages does this document have?",
            "answer": "The document contains multiple pages with detailed content.",
            "page": 1,
            "topic": "Document Structure",
            "difficulty": "easy"
        }
    ]

async def process_file_in_background(file_path: str, file_id: str, filename: str):
    """Background task to process the uploaded file."""
    try:
        # Update status to processing
        processed_docs[file_id].status = "processing"
        
        # Process the file
        result = process_uploaded_file(file_path, filename)
        
        if result["status"] == "completed":
            # Update the document with results
            questions = result.get("questions", {})
            metadata = result.get("metadata", {})
            
            processed_docs[file_id].metadata = metadata
            processed_docs[file_id].topics = list(questions.keys())
            processed_docs[file_id].question_count = sum(len(q) for q in questions.values())
            processed_docs[file_id].status = "completed"
            
            # Save the processed data to a JSON file
            output_path = os.path.join(UPLOAD_DIR, f"{file_id}.json")
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "metadata": metadata,
                    "questions": questions,
                    "structure": result.get("structure", {})
                }, f, indent=2)
        else:
            processed_docs[file_id].status = f"error: {result.get('error', 'Unknown error')}"
            
    except Exception as e:
        processed_docs[file_id].status = f"error: {str(e)}"
        # Clean up the file if processing fails
        if os.path.exists(file_path):
            os.remove(file_path)

@app.post("/upload/")
async def upload_file(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    """Upload and process a JSON or PDF file."""
    if not (file.filename.lower().endswith(('.json', '.pdf'))):
        raise HTTPException(status_code=400, detail="Only JSON and PDF files are supported")

    # Generate unique ID for this upload
    file_id = str(uuid.uuid4())
    file_ext = os.path.splitext(file.filename)[1].lower()
    file_path = os.path.join(UPLOAD_DIR, f"{file_id}{file_ext}")

    # Save uploaded file
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Create initial document entry
    doc = ProcessedDocument(
        id=file_id,
        filename=file.filename,
        upload_time=datetime.utcnow().isoformat(),
        metadata={"title": file.filename},
        page_count=0,
        question_count=0,
        topics=[],
        status="queued"
    )
    processed_docs[file_id] = doc
    
    # Start background processing
    background_tasks.add_task(process_file_in_background, file_path, file_id, file.filename)
    
    return {
        "id": file_id,
        "filename": file.filename,
        "status": "processing_started",
        "message": "File is being processed in the background. Check status using the document ID."
    }

@app.get("/api/documents/", response_model=List[ProcessedDocument])
async def list_documents():
    return list(processed_docs.values())

@app.get("/api/documents/{doc_id}", response_model=Dict[str, Any])
async def get_document(doc_id: str):
    if doc_id not in processed_docs:
        # Check if there's a processed JSON file
        json_path = os.path.join(UPLOAD_DIR, f"{doc_id}.json")
        if os.path.exists(json_path):
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return {
                    "id": doc_id,
                    "filename": data.get("metadata", {}).get("title", "Unknown"),
                    "status": "completed",
                    "metadata": data.get("metadata", {}),
                    "topics": list(data.get("questions", {}).keys()),
                    "question_count": sum(len(q) for q in data.get("questions", {}).values())
                }
        raise HTTPException(status_code=404, detail="Document not found")
    
    doc = processed_docs[doc_id]
    result = {
        "id": doc.id,
        "filename": doc.filename,
        "upload_time": doc.upload_time,
        "metadata": doc.metadata,
        "page_count": doc.page_count,
        "question_count": doc.question_count,
        "topics": doc.topics,
        "status": doc.status
    }
    
    # If processing is complete, include the questions
    if doc.status == "completed":
        json_path = os.path.join(UPLOAD_DIR, f"{doc_id}.json")
        if os.path.exists(json_path):
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                result["questions"] = data.get("questions", {})
    
    return result

@app.get("/api/documents/{doc_id}/questions", response_model=List[Dict[str, Any]])
async def get_questions(
    doc_id: str,
    topic: Optional[str] = None,
    difficulty: Optional[str] = None,
    limit: int = 10
):
    if doc_id not in processed_docs:
        raise HTTPException(status_code=404, detail="Document not found")
    
    with open(processed_docs[doc_id]["json_path"], "r", encoding="utf-8") as f:
        data = json.load(f)
    
    questions = data.get("questions", [])
    
    if topic:
        questions = [q for q in questions if q.get("topic") == topic]
    if difficulty:
        questions = [q for q in questions if q.get("difficulty", "").lower() == difficulty.lower()]
    
    return questions[:limit]

@app.get("/", response_class=HTMLResponse)
async def home_get(request: Request):
    return templates.TemplateResponse("index.html", {
        "request": request,
        "result": None,
        "error": None
    })

@app.post("/")
async def home_post(request: Request, file: UploadFile = File(None)):
    if not file:
        return templates.TemplateResponse("index.html", {
            "request": request,
            "error": "No file uploaded"
        }, status_code=400)
    
    try:
        # Generate unique ID for this upload
        file_id = str(uuid.uuid4())
        file_ext = os.path.splitext(file.filename)[1].lower()
        file_path = os.path.join(UPLOAD_DIR, f"{file_id}{file_ext}")

        # Save uploaded file
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Process the file
        result = process_uploaded_file(file_path, file.filename)
        
        if result["status"] == "completed":
            return templates.TemplateResponse("index.html", {
                "request": request,
                "result": {
                    "id": file_id,
                    "filename": file.filename,
                    "metadata": result.get("metadata", {}),
                    "questions": result.get("questions", {})
                }
            })
        else:
            raise Exception(result.get("error", "Error processing file"))
            
    except Exception as e:
        return templates.TemplateResponse("index.html", {
            "request": request,
            "error": str(e)
        }, status_code=500)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)