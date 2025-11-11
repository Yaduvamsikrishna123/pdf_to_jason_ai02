import fitz  # PyMuPDF
from typing import Dict, List, Any, Optional
import json
import os
from pathlib import Path
from dataclasses import dataclass, asdict
from datetime import datetime

@dataclass
class DocumentSection:
    title: str
    level: int
    page_start: int
    page_end: int
    content: str
    topics: List[str]

class PDFProcessor:
    def __init__(self):
        self.sections: List[DocumentSection] = []
        self.current_section = None
        self.min_section_length = 100  # Minimum characters to consider a section

    def extract_sections(self, doc) -> List[Dict]:
        """Extract logical sections from the PDF."""
        sections = []
        current_section = None
        
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            text = page.get_text("text")
            
            # Simple heuristic: Look for section headers (text in larger font)
            blocks = page.get_text("dict")["blocks"]
            
            for block in blocks:
                if "lines" in block:
                    for line in block["lines"]:
                        for span in line["spans"]:
                            # Consider text as a header if font size > 14
                            if span["size"] > 14 and len(span["text"].strip()) > 3:
                                if current_section:
                                    current_section.page_end = page_num
                                    if len(current_section.content) > self.min_section_length:
                                        sections.append(asdict(current_section))
                                
                                current_section = DocumentSection(
                                    title=span["text"].strip(),
                                    level=1 if span["size"] > 16 else 2,
                                    page_start=page_num,
                                    page_end=page_num,
                                    content="",
                                    topics=self._extract_topics(span["text"])
                                )
                            elif current_section:
                                current_section.content += span["text"] + "\n"
            
            # Add page break for better content separation
            if current_section:
                current_section.content += "\n\f"
        
        # Add the last section
        if current_section and len(current_section.content) > self.min_section_length:
            current_section.page_end = len(doc) - 1
            sections.append(asdict(current_section))
            
        return sections

    def _extract_topics(self, text: str) -> List[str]:
        """Extract potential topics from text (simplified)."""
        # This is a simplified version - consider using NLP for better topic extraction
        text = text.lower()
        topics = []
        
        # Simple keyword matching (expand this list as needed)
        topic_keywords = {
            "introduction": "introduction",
            "method": "methodology",
            "result": "results",
            "conclusion": "conclusion",
            "discussion": "discussion",
            "abstract": "abstract",
            "reference": "references"
        }
        
        for keyword, topic in topic_keywords.items():
            if keyword in text:
                topics.append(topic)
                
        return topics if topics else ["general"]

    def generate_questions(self, sections: List[Dict]) -> Dict[str, List[Dict]]:
        """Generate questions organized by topic."""
        questions_by_topic = {}
        
        for section in sections:
            topics = section.get("topics", ["general"])
            section_text = f"{section['title']}\n{section['content']}"
            
            # Generate questions for this section
            section_questions = self._generate_section_questions(section_text, section["title"])
            
            # Organize by topic
            for topic in topics:
                if topic not in questions_by_topic:
                    questions_by_topic[topic] = []
                questions_by_topic[topic].extend(section_questions)
        
        return questions_by_topic
    
    def _generate_section_questions(self, text: str, context: str) -> List[Dict]:
        """Generate questions for a section of text using LLM."""
        from .llm_structure import generate_unique_questions
        
        # Create a simplified JSON structure for the LLM
        section_json = {
            "pages": [{"content": text}]
        }
        
        try:
            # Get questions from LLM
            llm_response = generate_unique_questions(section_json)
            
            # The response should be a dictionary with questions organized by topic
            if isinstance(llm_response, dict) and "general" in llm_response:
                questions = llm_response["general"]
                
                # Add context to each question
                for question in questions:
                    question["context"] = context
                
                return questions
            else:
                print(f"Unexpected LLM response format: {llm_response}")
                raise ValueError("Invalid response format from LLM")
            
        except Exception as e:
            print(f"Error generating questions with LLM: {e}")
            # Fallback to basic questions if LLM fails
            return [
                {
                    "question": f"What is the main topic of the section: '{context}'?",
                    "answer": f"The section discusses {context}",
                    "context": context,
                    "type": "fallback",
                    "difficulty": "easy"
                },
                {
                    "question": "Can you summarize the key points from this section?",
                    "answer": "Please review the section for its key points",
                    "context": context,
                    "type": "open_ended",
                    "difficulty": "medium"
                }
            ]

def process_pdf_to_json(pdf_path: str) -> Dict[str, Any]:
    """Convert PDF to structured JSON with questions."""
    try:
        doc = fitz.open(pdf_path)
        processor = PDFProcessor()
        
        # Extract document structure
        sections = processor.extract_sections(doc)
        
        # Generate questions
        questions_by_topic = processor.generate_questions(sections)
        
        # Prepare final output
        result = {
            "metadata": {
                "title": doc.metadata.get("title", os.path.basename(pdf_path)),
                "author": doc.metadata.get("author", ""),
                "subject": doc.metadata.get("subject", ""),
                "creation_date": str(doc.metadata.get("creationDate", "")),
                "modification_date": str(doc.metadata.get("modDate", "")),
                "page_count": len(doc),
                "file_size": f"{os.path.getsize(pdf_path) / 1024 / 1024:.2f}MB",
                "processing_date": datetime.utcnow().isoformat(),
                "topics": list(set(t for section in sections for t in section.get("topics", [])))
            },
            "structure": {
                "sections": sections,
                "total_sections": len(sections)
            },
            "questions": questions_by_topic,
            "total_questions": sum(len(q) for q in questions_by_topic.values())
        }
        
        return result
        
    except Exception as e:
        raise Exception(f"Error processing PDF: {str(e)}")
    finally:
        if 'doc' in locals():
            doc.close()
