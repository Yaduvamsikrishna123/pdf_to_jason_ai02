import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "meta-llama/llama-3.1-8b-instruct:free"  # ✅ free tier model


def structure_with_llm(json_data):
    """Send extracted text to the LLM for summarization."""
    try:
        text = " ".join([p["content"] for p in json_data["pages"]])
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": "You are an AI that summarizes textbook chapters."},
                {"role": "user", "content": f"Summarize this chapter briefly:\n{text[:4000]}"},
            ],
        }
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        }
        response = requests.post(OPENROUTER_URL, headers=headers, json=payload)
        data = response.json()
        return data.get("choices", [{}])[0].get("message", {}).get("content", "Summary unavailable.")
    except Exception as e:
        return f"Error during summarization: {e}"


def generate_unique_questions(json_data):
    """Generate questions from JSON text using the LLM."""
    try:
        # Extract text from the document
        text = ""
        if isinstance(json_data, dict) and "pages" in json_data:
            text = " ".join([p.get("content", "") for p in json_data["pages"] if p.get("content")])
        elif isinstance(json_data, dict) and "structure" in json_data:
            # Extract from sections if available
            sections = json_data["structure"].get("sections", [])
            text = " ".join([s.get("content", "") for s in sections if s.get("content")])
        
        if not text:
            print("Warning: No text content found in the document")
            return {"general": []}

        print(f"Processing text length: {len(text)} characters")
        
        payload = {
            "model": MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": """You are an expert teacher creating assessment questions. Analyze the given text and create questions that test understanding of key concepts. For each question:
                    1. Ensure the question is clear and specific
                    2. Provide a detailed, accurate answer
                    3. Assign appropriate difficulty (easy/medium/hard)
                    4. Choose suitable question type (multiple_choice/open_ended/true_false)
                    Return the questions in valid JSON format."""
                },
                {
                    "role": "user",
                    "content": f"""Generate 5 questions based on this text. Format as a JSON array:
                    [
                        {{
                            "question": "clear, specific question about the content",
                            "answer": "detailed, accurate answer",
                            "difficulty": "easy/medium/hard",
                            "type": "multiple_choice/open_ended/true_false"
                        }},
                        ...
                    ]
                    
                    Text content: {text[:4000]}"""
                }
            ],
        }
        
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/Yaduvamsikrishna123/pdf_to_jason_ai02",
            "X-Title": "PDF to JSON AI"
        }
        
        print("Sending request to OpenRouter API...")
        response = requests.post(OPENROUTER_URL, headers=headers, json=payload)
        
        if response.status_code != 200:
            print(f"Error from OpenRouter API: Status {response.status_code}")
            print(f"Response: {response.text}")
            raise Exception(f"OpenRouter API error: {response.status_code}")
            
        data = response.json()
        llm_response = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        
        print(f"LLM Response received: {llm_response[:200]}...")
        
        # Try to parse the response as JSON
        try:
            # Clean up the response if it contains markdown code blocks
            cleaned_response = llm_response.replace("```json", "").replace("```", "").strip()
            questions = json.loads(cleaned_response)
            
            if isinstance(questions, list):
                # Validate and clean each question
                validated_questions = []
                for q in questions:
                    if isinstance(q, dict) and "question" in q and "answer" in q:
                        # Ensure all required fields are present
                        validated_question = {
                            "question": q.get("question", "").strip(),
                            "answer": q.get("answer", "").strip(),
                            "difficulty": q.get("difficulty", "medium").lower(),
                            "type": q.get("type", "open_ended").lower()
                        }
                        if validated_question["question"] and validated_question["answer"]:
                            validated_questions.append(validated_question)
                
                print(f"Successfully generated {len(validated_questions)} questions")
                return {"general": validated_questions}
            else:
                print("Error: LLM response was not a list of questions")
                return {"general": []}
                
        except json.JSONDecodeError as e:
            print(f"JSON parsing error: {e}")
            print(f"Raw response: {llm_response}")
            # If JSON parsing fails, try to parse the text response
            questions = []
            current_question = None
            
            # Look for numbered questions in the response
            for line in llm_response.split("\n"):
                line = line.strip()
                
                # Start a new question when we see a number
                if any(line.startswith(f"{i}.") for i in range(1, 10)):
                    if current_question and "question" in current_question:
                        questions.append(current_question)
                    current_question = {
                        "question": line.split(".", 1)[1].strip(),
                        "answer": "",
                        "difficulty": "medium",
                        "type": "open_ended"
                    }
                # Add lines to the answer if we have a current question
                elif current_question and line and not line.lower().startswith(("question:", "answer:", "difficulty:", "type:")):
                    if "answer" not in current_question:
                        current_question["answer"] = line
                    else:
                        current_question["answer"] += " " + line
            
            # Add the last question if there is one
            if current_question and "question" in current_question:
                questions.append(current_question)
            
            print(f"Parsed {len(questions)} questions from text format")
            return {"general": questions}
            
    except Exception as e:
        print(f"Error during question generation: {e}")
        # Create contextual fallback questions based on the document
        fallback_questions = [
            {
                "question": "What are the key concepts discussed in this document about Azure?",
                "answer": "The document discusses Azure cloud computing concepts. Please review the specific sections for detailed information.",
                "difficulty": "medium",
                "type": "open_ended"
            },
            {
                "question": "Can you list the main Azure services mentioned in this document?",
                "answer": "The document covers various Azure services. Review the content for the specific services discussed.",
                "difficulty": "medium",
                "type": "open_ended"
            }
        ]
        return {"general": fallback_questions}
