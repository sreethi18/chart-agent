AI-Powered Autonomous Data Visualization Agent
Overview

The AI-Powered Autonomous Data Visualization Agent is a multi-agent AI system built using Python, CrewAI, and OpenAI GPT-4o that automatically transforms raw CSV datasets into meaningful visual insights using natural language requests.

Instead of manually analyzing data and writing visualization code, users simply provide a dataset and ask questions in plain English. The system autonomously selects the best visualization, generates Python code, executes it, validates the output, and delivers high-quality charts.

Features
Intelligent Data Analysis
Automatic dataset profiling
Numeric and categorical column detection
Statistical summary generation
Relevant column identification based on user requests
Autonomous Visualization Planning
Understands natural language requests
Automatically selects the most appropriate chart type
Chooses the best visualization library
Supports diverse chart generation
Dynamic Code Generation
Generates executable Python visualization code
Uses Pandas, Matplotlib, Seaborn, and Plotly
Automatically creates titles, labels, legends, and annotations
AI-Powered Chart Review
Uses GPT-4o Vision to visually inspect generated charts
Validates readability and correctness
Detects missing labels, poor formatting, and incorrect chart types
Self-Correcting Workflow
Automatically identifies chart issues
Regenerates improved visualizations
Performs multiple review-and-fix iterations
Chart Diversity

Supports multiple visualization types:

Bar Charts
Histograms
Scatter Plots
Bubble Charts
Heatmaps
Pie Charts
Donut Charts
Line Charts
Choropleth Maps
Treemaps
Boxplots
Violin Plots
System Architecture

The project consists of six specialized AI agents:

1. Data Profiling Agent

Analyzes dataset structure, identifies relevant columns, and generates dataset statistics.

2. Chart Planning Agent

Interprets user intent and selects the most suitable visualization strategy.

3. Code Generation Agent

Generates complete Python visualization scripts dynamically.

4. Code Execution Agent

Executes generated code and validates chart creation.

5. Chart Review Agent

Uses GPT-4o Vision to evaluate chart quality and correctness.

6. Automated Fix Loop

Repairs charts automatically when issues are detected.

Technologies Used
AI & Multi-Agent Framework
CrewAI
OpenAI GPT-4o
Data Processing
Pandas
NumPy
Visualization Libraries
Matplotlib
Seaborn
Plotly
Kaleido
Configuration & Validation
Pydantic
Python-dotenv
Pillow
Programming Language
Python 3.10+
Installation

Clone the repository:

git clone https://github.com/sreethi18/chart-agent.git
cd chart-agent

Create a virtual environment:

python -m venv venv

Activate the environment:

Windows:

venv\Scripts\activate

Mac/Linux:

source venv/bin/activate

Install dependencies:

pip install -r requirements.txt
