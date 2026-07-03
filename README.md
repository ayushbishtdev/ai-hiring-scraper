# AI Hiring Data Scraper (Free Intel Agent)

An asynchronous web scraping automation tool built with Python, Playwright, and LangChain. This script takes a list of target companies, scrapes their Naukri job listings and recent LinkedIn hiring announcements via DuckDuckGo, and processes the raw text through Google's Gemini AI to generate a structured JSON report of hiring activity from the last 7 days.

## Prerequisites
* Python 3.8+
* A valid Google Gemini API Key

## Installation

1. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Install Playwright browsers:
   ```bash
   playwright install chromium
   ```

3. Set up your environment variables by creating a `.env` file in the root directory:
   ```env
   GEMINI_API_KEY=your_actual_api_key_here
   ```

## Usage
1. Modify the `target_companies.json` file with the companies you wish to research.
2. Run the agent:
   ```bash
   python free_agent.py
   ```
3. A JSON report (e.g., `daily_hiring_report_2026-07-03_12-00-00.json`) will be generated in your project folder.

---

## Legal and Ethical Web Scraping Disclaimer
**Important Notice:** This repository and the accompanying code are provided strictly for educational and research purposes.

By cloning, downloading, or using this code in any capacity, you acknowledge and agree to the following:

* **Compliance with Terms of Service:** You are solely responsible for ensuring that your use of this web scraper complies with the Terms of Service (ToS) of any website you target. Many platforms explicitly prohibit automated data extraction.
* **Respect for Infrastructure (Rate Limiting):** You agree to use this code responsibly. Always implement adequate delays (sleep timers) between requests to avoid degrading the performance of the target website's servers. Do not conduct Denial of Service (DoS) attacks disguised as data scraping.
* **Data Privacy:** This tool is not intended for the extraction of Personally Identifiable Information (PII), copyrighted materials, or data secured behind authentication barriers without explicit authorization.
* **No Liability:** The author(s) of this repository are not responsible for any legal repercussions, IP bans, account suspensions, or damages that may occur as a result of using this code. You use this software entirely at your own risk.

Please be a good citizen of the web. Scrape ethically, responsibly, and legally.
