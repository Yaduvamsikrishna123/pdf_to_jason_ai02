from setuptools import setup, find_packages

setup(
    name="pdf-to-json-ai",
    version="0.1.0",
    packages=find_packages(include=['app*', 'data*']),
    install_requires=[
        "fastapi>=0.68.0",
        "uvicorn[standard]>=0.15.0",
        "jinja2>=3.0.0",
        "python-multipart>=0.0.5",
        "starlette>=0.19.0",
        "pdfplumber>=0.10.3",
        "pymupdf>=1.22.6",
        "pytesseract>=0.3.10",
        "pdf2image>=1.16.3",
        "pillow>=10.0.1",
        "camelot-py[cv]>=0.11.0",
        "opencv-python-headless>=4.8.1.78",
        "pymongo>=4.5.0",
        "requests>=2.31.0",
        "pandas>=2.1.1",
        "python-dotenv>=1.0.0",
        "langchain>=1.0.2",
        "openai>=1.0.0",
    ],
    python_requires=">=3.10",
)
