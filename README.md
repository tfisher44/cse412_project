# Cropland Database Agent Application

### Start the Interface:
streamlit run app/chat_interface.py

python -m streamlit run app/chat_interface.py

# cse412_project


### Project Structure
```text
CSE 412 - Phase 3/
│
├── app/                 
│   ├── agent.py                 
│   ├── chat_interface.py       
│   └── tools.py               
│      
├── database_ops/
│   ├── insert_data.sql               
│   ├── schema.sql      
│   └── sql_queries.sql     
│       
├── .env.example   
├── .gitignore   
├── README.md                    
└── requirements.txt                
```

### Prerequisites

Before running the project, make sure the following are installed:
- Python 3
- PostgreSQL
- Git
- Google Gemini API Key


### How to run the project
### 1. Clone the Repository

```bash
git clone https://github.com/tfisher44/cse412_project.git
cd cse412_project
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the virtual environment based on your operating system.

**Windows (Git Bash):**

```bash
source .venv/Scripts/activate
```

### 3. Install Dependencies

Install the required Python packages:

```bash
python -m pip install -r requirements.txt
```

### 4. Set Up the Database

Make sure PostgreSQL is installed and running.



### 5. Configure Environment Variables

Create a `.env.local` file in the root directory using `.env.example`
as a template.

```bash
cp .env.example .env.local
```


Configure the database connection in `.env.local`:

```env
DB_NAME=agriculture_db
DB_USER=postgres
DB_PASSWORD=your_postgresql_password
DB_HOST=localhost
DB_PORT=5432
GEMINI_API_KEY=your_API_key
```

Add your Google Gemini API key using the environment variable
specified in `.env.example`.

> **Note:** Do not commit `.env.local` to GitHub!!!

### 6. Run the Application

From the root directory of the project, run:

```bash
python -m streamlit run app/chat_interface.py
```

The application should automatically open in your browser.
If it does not, navigate to:

[http://localhost:8501](http://localhost:8501)

To stop the application, press `Ctrl + C` in the terminal.


## Running Tests

The project uses pytest to test database connectivity, SQL execution,
schema retrieval, and visualization generation.

### Run All Tests

```bash
python -m pytest -v
```

### Run Individual Tests

**SQL Execution Tests:**

```bash
python -m pytest test_execute_sql.py -v
```

**Database Schema Tests:**

```bash
python -m pytest test_database_schema.py -v
```

**Visualization Tests:**

```bash
python -m pytest test_visualize_result.py -v
```

The PostgreSQL database must be running and the environment variables
must be correctly configured before running the database-related tests.
