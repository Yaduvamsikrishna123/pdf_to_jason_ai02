# PDF to JSON Converter

A web application that converts PDF files to structured JSON format using AI-powered processing.

## Features

- Upload PDF files through a user-friendly web interface
- Process PDFs to extract structured data
- View and download the converted JSON output
- Clean and responsive design

## Prerequisites

- Python 3.8+
- pip (Python package manager)
- Git (for version control)

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/Yaduvamsikrishna123/pdf_to_jason_ai02.git
   cd pdf_to_jason_ai02
   ```

2. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # On Windows
   ```

3. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. Run the application:
   ```bash
   python -m app.main
   ```

2. Open your web browser and navigate to `http://localhost:5000`

3. Upload a PDF file and wait for the processing to complete

4. View or download the converted JSON output

## Project Structure

```
├── app/
│   ├── static/          # Static files (CSS, JS, images)
│   ├── templates/       # HTML templates
│   ├── __init__.py
│   ├── app.py           # Main application setup
│   ├── db.py            # Database operations
│   ├── llm_structure.py # AI processing logic
│   ├── main.py          # Application entry point
│   ├── pdf_preprocessing.py  # PDF processing utilities
│   └── pdf_processor.py      # PDF to JSON conversion logic
├── uploads/             # Directory for uploaded PDFs
├── .gitignore
├── README.md
├── requirements.txt
└── setup.py
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contact

For any questions or feedback, please open an issue on GitHub.
