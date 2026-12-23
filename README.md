\# SmartRoute AI – Intelligent LLM Gateway



!\[Python](https://img.shields.io/badge/Python-3.12-blue)

!\[FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)

!\[Docker](https://img.shields.io/badge/Docker-Containerized-2496ED)

!\[Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B)

!\[CI](https://github.com/Prabhas026/SmartRoute-AI/actions/workflows/ci.yml/badge.svg)



\*\*SmartRoute AI\*\* is an intelligent Large Language Model (LLM) Gateway designed to optimize AI request handling through model routing, response caching, fallback mechanisms, AI-powered response evaluation, and real-time monitoring.



The platform provides a centralized interface for interacting with LLMs while tracking performance, token consumption, and estimated API costs.



\## Key Features



\- \*\*Intelligent Model Routing:\*\* Selects an appropriate LLM based on prompt complexity.

\- \*\*LLM Integration:\*\* Integrates with Groq-hosted models, including `openai/gpt-oss-20b` and `openai/gpt-oss-120b`.

\- \*\*Automatic Fallback:\*\* Switches to an alternative model when the primary model fails.

\- \*\*Retry Mechanism:\*\* Handles temporary API failures through retries.

\- \*\*Response Caching:\*\* Uses caching with a 24-hour TTL to reduce repeated API calls.

\- \*\*AI Response Evaluation:\*\* Evaluates generated responses using relevance, completeness, and quality scores.

\- \*\*Heuristic Evaluation:\*\* Provides a fallback evaluation method when AI evaluation is unavailable.

\- \*\*LLMOps Monitoring:\*\* Tracks requests, success rates, failures, latency, and token usage.

\- \*\*Cost Tracking:\*\* Estimates generation and evaluation costs.

\- \*\*Interactive Dashboard:\*\* Visualizes performance, model comparisons, evaluation results, and request history.

\- \*\*Automated Testing:\*\* Uses pytest and GitHub Actions for continuous integration.

\- \*\*Docker Support:\*\* Containerizes the backend for consistent deployment.



\## System Architecture



```mermaid

flowchart TD

&#x20;   A\[User] --> B\[Streamlit Dashboard / API Client]

&#x20;   B --> C\[FastAPI LLM Gateway]

&#x20;   C --> D\[Intelligent Model Router]

&#x20;   D --> E\[Groq LLM API]

&#x20;   E --> F\[Response]

&#x20;   F --> G\[AI Evaluation]

&#x20;   G --> H\[Response Cache]

&#x20;   H --> I\[SQLite Database]

&#x20;   I --> J\[Monitoring Dashboard]

```



\## Technology Stack



| Component | Technologies |

|---|---|

| Programming Language | Python |

| Backend Framework | FastAPI |

| LLM Provider | Groq API |

| Language Models | GPT-OSS 20B, GPT-OSS 120B |

| Frontend Dashboard | Streamlit |

| Database | SQLite |

| Caching | TTL-based response caching |

| Testing | Pytest, Pytest-Asyncio |

| API Communication | HTTPX |

| Containerization | Docker, Docker Compose |

| CI/CD | GitHub Actions |



\## Project Structure



```text

SmartRoute-AI/

│

├── backend/

│   ├── config.py

│   ├── database.py

│   ├── main.py

│   ├── router.py

│   ├── llm\_service.py

│   ├── cache.py

│   ├── evaluation.py

│   ├── test\_api.py

│   ├── test\_cache.py

│   ├── test\_evaluation.py

│   ├── test\_failure.py

│   ├── test\_llm\_service.py

│   └── test\_router.py

│

├── .github/

│   └── workflows/

│       └── ci.yml

│

├── dashboard.py

├── evaluation\_dataset.json

├── evaluation\_report.json

├── run\_evaluation.py

├── check\_evaluations.py

├── Dockerfile

├── docker-compose.yml

├── requirements.txt

├── .env.example

├── .gitignore

└── README.md

```



\## Installation and Setup



\### 1. Clone the Repository



```bash

git clone https://github.com/Prabhas026/SmartRoute-AI.git

cd SmartRoute-AI

```



\### 2. Create a Virtual Environment



```bash

python -m venv .venv

```



Activate it on Windows:



```cmd

.venv\\Scripts\\activate

```



\### 3. Install Dependencies



```bash

pip install -r requirements.txt

```



\### 4. Configure Environment Variables



Create your local `.env` file using the example:



```cmd

copy .env.example .env

```



Open `.env` and configure your Groq API key:



```env

GROQ\_API\_KEY=your\_groq\_api\_key\_here

```



\*\*Important:\*\* Never commit your actual `.env` file or expose your API key publicly.



\### 5. Start the Backend



From the project root:



```cmd

cd backend

uvicorn main:app --reload --host 0.0.0.0 --port 8001

```



The backend will be available at:



\- API: http://127.0.0.1:8001

\- Interactive API documentation: http://127.0.0.1:8001/docs

\- Health check: http://127.0.0.1:8001/health



\### 6. Start the Dashboard



Open another terminal, navigate to the project root, activate the environment, and run:



```cmd

.venv\\Scripts\\activate

streamlit run dashboard.py

```



The dashboard will be available at:



http://localhost:8501



\## Docker Deployment



Make sure Docker Desktop is running.



Build and start the application:



```bash

docker compose up --build -d

```



Check running containers:



```bash

docker compose ps

```



View backend logs:



```bash

docker compose logs -f

```



Stop the application:



```bash

docker compose down

```



The backend is exposed on port `8001`. Docker Compose uses a persistent volume for database storage.



\## API Endpoints



| Endpoint | Method | Description |

|---|---|---|

| `/` | GET | API information |

| `/health` | GET | Backend health status |

| `/chat` | POST | Generate an LLM response |

| `/stats` | GET | Request and usage statistics |

| `/cache-stats` | GET | Cache performance statistics |

| `/evaluation-stats` | GET | AI evaluation statistics |

| `/request-history` | GET | Request history |



For request schemas and interactive testing, visit:



http://127.0.0.1:8001/docs



\## Monitoring and Evaluation



SmartRoute AI provides monitoring capabilities for:



\- Total and successful requests.

\- Failed requests and success rate.

\- Input and output token consumption.

\- Estimated generation and evaluation costs.

\- Response latency.

\- Cache hits and misses.

\- AI evaluation scores.

\- Model performance comparisons.

\- Request history.



The system also includes an evaluation dataset and scripts for running and checking model evaluations.



\## Automated Testing



Run the complete test suite:



```bash

pytest backend/ -v

```



The project uses GitHub Actions to automatically execute tests when changes are pushed to the `master` branch or submitted through pull requests.



\## Future Enhancements



\- Advanced routing using model performance and historical data.

\- Additional LLM provider integrations.

\- Semantic caching.

\- Enhanced analytics and observability.

\- Production deployment and scalable infrastructure.

\- Advanced benchmarking and model optimization.



\## Author



\*\*Prabhas\*\*



GitHub: \[@Prabhas026](https://github.com/Prabhas026)



\## License



This project is available for educational and research purposes. Add a formal license before redistributing it under specific open-source terms.



