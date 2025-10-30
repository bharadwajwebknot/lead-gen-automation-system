import requests
import json
import os
from bs4 import BeautifulSoup
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
apollo_api_key = os.getenv("APOLLO_API_KEY")
openai_api_key = os.getenv("OPENAI_API_KEY")

APOLLO_API_URL = "https://api.apollo.io/api/v1/mixed_companies/search"

def apollo_search(industry_keywords, employee_range, location, num_leads=10):
    """
    Search companies from Apollo.io based on keywords, employee range, and location.
    """

    headers = {
        "Cache-Control": "no-cache",
        "Content-Type": "application/json",
        "X-Api-Key": apollo_api_key,
    }

    # ✅ Apollo expects STRINGS, not arrays, for keyword/location
    payload = {
        "q_organization_keywords": industry_keywords,  # e.g. "AI, SaaS"
        "organization_num_employees_ranges": [employee_range],  # e.g. ["11-50"]
        "person_locations": [location],  # e.g. ["San Francisco, CA"]
        "page": 1,
        "per_page": 5
    }

    try:
        response = requests.post(APOLLO_API_URL, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()

        # Apollo returns companies under "organizations"
        companies = data.get("organizations", [])
        return companies[:num_leads]

    except requests.exceptions.HTTPError as e:
        print("❌ Apollo API request failed:", e)
        print("🔍 Response text:", e.response.text)
        return []

def scrape_website(url):
    print(f"\n[DEBUG] Scraping website: {url}")
    try:
        resp = requests.get(url, timeout=10)
        print(f"[DEBUG] Fetched website status code: {resp.status_code}")
        soup = BeautifulSoup(resp.text, 'html.parser')
        texts = soup.stripped_strings
        joined_text = ' '.join(list(texts)[:300])
        print(f"[DEBUG] Sample scraped text: {joined_text[:140]}...")
        return joined_text
    except Exception as e:
        print(f"[ERROR] Failed to scrape website {url}: {e}")
        return ""

def generate_personalized_message(company_info, website_text, openai_key):
    print(f"\n[DEBUG] Generating personalized message for company: {company_info.get('name', 'Unknown')}")
    try:
        client = OpenAI(api_key=openai_key)
        prompt = f"You are an outreach specialist. Read the company info: {json.dumps(company_info)} and website overview: {website_text}. Write a short, tailored sales message pitching computer hardware tailored to this company's needs."
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=120
        )
        message = completion.choices[0].message.content.strip()
        print(f"[DEBUG] Generated message: {message}")
        return message
    except Exception as e:
        print(f"[ERROR] Failed to generate message: {e}")
        return "[AI message generation failed]"

def main():
    print("\n[DEBUG] Running lead generation automation script")
    load_dotenv()
    global apollo_api_key, openai_api_key
    apollo_api_key = os.getenv("APOLLO_API_KEY")
    openai_api_key = os.getenv("OPENAI_API_KEY")
    companies = apollo_search(industry_keywords="AI, SaaS", employee_range="11-50", location="San Francisco, CA", num_leads=10)

    print(f"[DEBUG] Companies found: {len(companies)}")
    output = []
    for i, company in enumerate(companies):
        print(f"\n[DEBUG] Processing company {i+1}/{len(companies)}: {company.get('name', 'Unknown')}")
        website = company.get('website_url') or company.get('website')
        website_text = scrape_website(website) if website else ""
        personalized_message = generate_personalized_message(company, website_text, openai_api_key)
        output.append({
            "company": company,
            "website_text": website_text,
            "personalized_message": personalized_message
        })
    print(f"\n[DEBUG] Writing output to outreach_results.json (total companies: {len(output)})")
    try:
        with open("outreach_results.json", "w", encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        print("[DEBUG] Lead generation and messaging completed. Results saved to outreach_results.json.")
    except Exception as e:
        print(f"[ERROR] Failed to write JSON results: {e}")

if __name__ == "__main__":
    main()
