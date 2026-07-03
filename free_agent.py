import asyncio
import json
import urllib.parse
from datetime import datetime, timedelta
from typing import List, Literal, Optional
from pydantic import BaseModel, Field, ValidationError
from playwright.async_api import async_playwright
from playwright_stealth import Stealth
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

# --- PYDANTIC SCHEMAS ---
class CompanyTarget(BaseModel):
    company_name: str
    naukri_link: str
    linkedin_profile_link: Optional[str] = "Not provided"

class JobPosting(BaseModel):
    job_title: str = Field(description="The title of the job posting")
    location: str = Field(description="The location of the job")
    experience_required: str = Field(description="Experience required")
    date_posted: str = Field(description="Exact date the job was posted")
    job_url: str = Field(description="URL to the job posting")

class JobPostingsList(BaseModel):
    jobs: List[JobPosting]

class RecentHire(BaseModel):
    name: str = Field(description="Name of the person who joined")
    role: str = Field(description="The job title or role they assumed")
    # UPDATED: Explicitly asking for date_of_joining
    date_of_joining: str = Field(description="Exact date they joined or announced it")
    confidence: Literal["High", "Medium", "Low"] = Field(description="Confidence level")

class RecentHiresList(BaseModel):
    hires: List[RecentHire]

class FreeIntelAgent:
    def __init__(self):
        # UPDATED MODEL: Using gemini-3.1-flash-lite for maximum free-tier rate limits (15 RPM / 1000 daily)
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-3.1-flash-lite", 
            temperature=0, 
            api_key="ADD_YOUR_API_KEY",
            timeout=120, 
            max_retries=2 
        )

    async def _scrape_page(self, context, url: str) -> str:
        """Scrapes a page using an existing Playwright context to save resources."""
        print(f"[*] Browsing to: {url}")
        page = await context.new_page()
        
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=15000)
            # SPEED OPTIMIZATION: Dropped wait time from 10s to 3s to speed up the run
            await page.wait_for_timeout(3000) 
            content = await page.evaluate("document.body.innerText")
        except Exception as e:
            print(f"[!] Error loading page {url}: {e}")
            content = ""
        finally:
            await page.close()
            
        return content

    def _extract_data_sync(self, raw_data: str, schema_class, system_prompt: str):
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "Raw Data: {raw_data}")
        ])
        structured_llm = self.llm.with_structured_output(schema_class)
        chain = prompt | structured_llm
        
        try:
            return chain.invoke({"raw_data": raw_data[:15000]})
        except Exception as e:
            print(f"\n[!] LLM Extraction Error: {e}")
            return None

    async def run(self, company_name: str, naukri_url: str, context):
        print(f"\n--- SCRAPING {company_name.upper()} ---")
        raw_jobs = await self._scrape_page(context, naukri_url)
        
        query = f'site:linkedin.com/posts "{company_name}" "excited to join"'
        duckduckgo_url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(query)}"
        raw_posts = await self._scrape_page(context, duckduckgo_url)
        
        print("\n[*] Passing data to Gemini AI...")
        
        # --- DATE FILTERING LOGIC ---
        today = datetime.now()
        one_week_ago = today - timedelta(days=7)
        date_context = f"Today's exact date is {today.strftime('%B %d, %Y')}. The strict 1-week cutoff is {one_week_ago.strftime('%B %d, %Y')}."
        
        job_prompt = (
            f"{date_context} Extract job postings from this text. "
            "CRITICAL RULES: "
            "1. STRICTLY EXCLUDE any jobs posted before the 1-week cutoff. "
            "2. Only return jobs posted within the last 7 days. "
            "3. Output 'Unknown' for missing fields."
        )
        jobs_data = await asyncio.to_thread(
            self._extract_data_sync, raw_jobs, JobPostingsList, job_prompt
        )
        
        hire_prompt = (
            f"{date_context} Identify users announcing they joined the company from these search results. "
            "CRITICAL RULES: "
            "1. STRICTLY EXCLUDE anyone who joined before the 1-week cutoff. "
            "2. Only return hires from the last 7 days. "
            "3. Make sure to capture the exact 'date_of_joining'."
        )
        hires_data = await asyncio.to_thread(
            self._extract_data_sync, raw_posts, RecentHiresList, hire_prompt
        )
        
        return {
            "company": company_name,
            "jobs": [job.model_dump() for job in jobs_data.jobs] if jobs_data else [],
            "recent_hires": [hire.model_dump() for hire in hires_data.hires] if hires_data else []
        }

async def process_batch_file(input_file: str):
    try:
        with open(input_file, 'r') as file:
            raw_companies = json.load(file)
            
        companies_to_research = [CompanyTarget(**data) for data in raw_companies]
    except FileNotFoundError:
        print(f"[!] Error: Could not find {input_file}")
        return
    except ValidationError as e:
        print(f"[!] Input JSON Validation Error:\n{e}")
        return

    agent = FreeIntelAgent()
    all_reports = []
    total_companies = len(companies_to_research)

    timestamp_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    output_filename = f"daily_hiring_report_{timestamp_str}.json"

    print(f"\n=========================================")
    print(f"STARTING BATCH JOB: {total_companies} Companies Loaded")
    print(f"=========================================\n")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        await Stealth().apply_stealth_async(context)

        for index, target in enumerate(companies_to_research):
            print(f"\n>>> PROCESSING {index + 1} OF {total_companies}: {target.company_name} <<<")
            
            try:
                result = await agent.run(
                    company_name=target.company_name,
                    naukri_url=target.naukri_link,
                    context=context
                )
                
                result['linkedin_profile_url'] = target.linkedin_profile_link
                all_reports.append(result)
                
                with open(output_filename, 'w') as out_file:
                    json.dump(all_reports, out_file, indent=2)
                    
            except Exception as e:
                print(f"[!] Critical error processing {target.company_name}: {e}")
                print("[*] Skipping to next company to keep batch alive...")

            # Reduced pause from 60s to 30s since we switched to a model with better limits
            if index + 1 < total_companies:
                print(f"\n[*] Pausing 30s to respect rate limits...")
                await asyncio.sleep(30)

        await browser.close()
        
    print(f"\n=========================================")
    print(f"[SUCCESS] ALL DONE! Report saved to: {output_filename}")
    print(f"=========================================\n")

if __name__ == "__main__":
    asyncio.run(process_batch_file("target_companies.json"))