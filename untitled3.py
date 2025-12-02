# -*- coding: utf-8 -*-
"""
Created on Wed Nov 19 01:57:50 2025

@author: Romain
"""

import requests
import base64
import json
import subprocess
import os
import csv
import time

GITHUB_API_URL = "https://api.github.com/repos/{owner}/{repo}/readme"

def get_all_public_repos(token=None, max_pages=50):
    all_repos = []
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    for page in range(1, max_pages + 1):
        url = f"https://api.github.com/repositories?since={page * 1000}"
        print("Fetching page", page)

        response = requests.get(url, headers=headers)

        if response.status_code != 200:
            break

        data = response.json()
        for repo in data:
            all_repos.append((repo["owner"]["login"], repo["name"]))

    return all_repos


def fetch_readme(owner, repo, token=None):
    """Fetch README.md from GitHub using the public API."""
    url = GITHUB_API_URL.format(owner=owner, repo=repo)
    
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        raise Exception(f"Failed to fetch README: {response.text}")

    data = response.json()
    readme_content = base64.b64decode(data["content"]).decode("utf-8", errors="replace")
    return readme_content


def analyze_with_ollama(text, model="llama3"):
    """Send text to Ollama for analysis and return JSON."""
    prompt = f"""
    You are a helpful AI assistant. Analyze the following README :

    --- README ---
    {text}
    ----------------

    Provide:

    1. Main topic of the repository  
    2. High-quality summary (5–8 sentences)
    3. Keywords

    Return ONLY this JSON format (NO extra text):

    {{
        "main_topic": "...",
        "summary": "...",
        "keywords": ["...", "...", "..."]
    }}
    """

    process = subprocess.Popen(
        ["ollama", "run", model],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    output, error = process.communicate(prompt)

    # Attempt JSON parsing
    try:
        return json.loads(output)
    except json.JSONDecodeError:
        cleaned = output[output.find("{"): output.rfind("}") + 1]
        return json.loads(cleaned)


def save_json(owner, repo, analysis_dict):
    """Save JSON analysis in a dedicated folder."""
    folder = f"{owner}_{repo}_analysis"
    os.makedirs(folder, exist_ok=True)

    with open(f"{folder}/analysis.json", "w", encoding="utf-8") as f:
        json.dump(analysis_dict, f, ensure_ascii=False, indent=4)

    print("JSON saved at:", f"{folder}/analysis.json")


def save_csv(owner, repo, analysis_dict):
    """Append row to global CSV database."""
    folder = "all_results"
    os.makedirs(folder, exist_ok=True)

    csv_path = os.path.join(folder, "results.csv")
    file_exists = os.path.isfile(csv_path)

    with open(csv_path, "a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)

        if not file_exists:
            writer.writerow(["owner", "repo", "main_topic", "summary", "keywords"])

        writer.writerow([
            owner,
            repo,
            analysis_dict.get("main_topic", ""),
            analysis_dict.get("summary", ""),
            ", ".join(analysis_dict.get("keywords", []))
        ])

    print("CSV updated:", csv_path)


def save_results(owner, repo, readme, analysis_dict):
    """Save README and analysis.txt (as readable text)."""
    folder = f"{owner}_{repo}_analysis"
    os.makedirs(folder, exist_ok=True)

    # Save README
    with open(f"{folder}/README.md", "w", encoding="utf-8") as f:
        f.write(readme)

    # Save analysis in readable text
    with open(f"{folder}/analysis.txt", "w", encoding="utf-8") as f:
        f.write(json.dumps(analysis_dict, indent=4, ensure_ascii=False))

    print(f"Saved results in: {folder}/")


if __name__ == "__main__":
    token=None
    repos = get_all_public_repos(token, max_pages=1000)
    print(len(repos))
    for owner, repo in repos:
        #owner = input("GitHub owner/org: ")
        #repo = input("Repository name: ")
        #token = input("GitHub token (optional, press Enter to skip): ") or None
        
        print("\nFetching README...")
        try :
            readme_text = fetch_readme(owner, repo, token)
        
            #print("Analyzing with Ollama...")
            analysis_result = analyze_with_ollama(readme_text)
        
            save_results(owner, repo, readme_text, analysis_result)
            save_json(owner, repo, analysis_result)
            save_csv(owner, repo, analysis_result)
        except Exception as e:
            print("Error:", e) 
            continue
        #print("\nDone!")
        time.sleep(2)
