from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse
from typing import List, Optional
import meilisearch

app = FastAPI()
client = meilisearch.Client('http://localhost:7700', 'my_secret_master_key')
index = client.index('web_pages')

HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Multi-Site Search Engine</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 960px; margin: 40px auto; padding: 0 20px; color: #202124; }
        h1 { color: #1a73e8; margin-bottom: 20px; }
        input[type="text"] { width: 100%; box-sizing: border-box; padding: 14px 18px; font-size: 16px; border: 1px solid #dfe1e5; border-radius: 24px; outline: none; box-shadow: 0 1px 6px rgba(32,33,36,0.15); }
        .layout { display: flex; gap: 32px; margin-top: 25px; }
        .sidebar { width: 230px; flex-shrink: 0; border-right: 1px solid #eee; padding-right: 16px; }
        .sidebar h3 { font-size: 14px; text-transform: uppercase; color: #5f6368; margin-top: 0; }
        .facet-item { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; font-size: 14px; cursor: pointer; }
        .main { flex: 1; }
        .stats { color: #70757a; font-size: 14px; margin-bottom: 20px; }
        .result { margin-bottom: 26px; }
        .result a { font-size: 19px; color: #1a0dab; text-decoration: none; }
        .result a:hover { text-decoration: underline; }
        .url { color: #006621; font-size: 13px; margin: 3px 0; }
        .snippet { color: #4d5156; font-size: 14px; line-height: 1.5; }
        em { font-weight: bold; font-style: normal; background: #fff3cd; padding: 0 2px; }
    </style>
</head>
<body>
    <h1>My Multi-Site Search Engine</h1>
    <input type="text" id="searchBox" placeholder="Search Python.org, Wikipedia, and Hacker News..." autofocus>

    <div class="layout">
        <aside class="sidebar">
            <h3>Filter by Website</h3>
            <div id="facets"></div>
        </aside>
        <main class="main">
            <div class="stats" id="stats"></div>
            <div id="results"></div>
        </main>
    </div>

    <script>
        const searchBox = document.getElementById('searchBox');
        const resultsDiv = document.getElementById('results');
        const statsDiv = document.getElementById('stats');
        const facetsDiv = document.getElementById('facets');
        let selectedDomains = new Set();

        async function runSearch() {
            const query = searchBox.value;
            const params = new URLSearchParams({ q: query });
            selectedDomains.forEach(d => params.append('domains', d));

            const res = await fetch(`/api/search?${params.toString()}`);
            const data = await res.json();

            statsDiv.textContent = `Found ${data.estimatedTotalHits} results in ${data.processingTimeMs} ms`;

            // Render sidebar domain checkboxes with live counts
            const domainCounts = data.facetDistribution?.domain || {};
            const allDomains = new Set([...Object.keys(domainCounts), ...selectedDomains]);
            facetsDiv.innerHTML = Array.from(allDomains).map(domain => `
                <label class="facet-item">
                    <input type="checkbox" value="${domain}" ${selectedDomains.has(domain) ? 'checked' : ''} onchange="toggleDomain('${domain}')">
                    <span>${domain} (${domainCounts[domain] || 0})</span>
                </label>
            `).join('');

            // Render search hits
            resultsDiv.innerHTML = data.hits.map(hit => `
                <div class="result">
                    <a href="${hit.url}" target="_blank">${hit._formatted.title}</a>
                    <div class="url">${hit.url}</div>
                    <div class="snippet">${hit._formatted.content}</div>
                </div>
            `).join('');
        }

        function toggleDomain(domain) {
            if (selectedDomains.has(domain)) {
                selectedDomains.delete(domain);
            } else {
                selectedDomains.add(domain);
            }
            runSearch();
        }

        searchBox.addEventListener('input', runSearch);
        runSearch();
    </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
def home():
    return HTML_PAGE

@app.get("/api/search")
def search(q: str = "", domains: Optional[List[str]] = Query(default=None)):
    search_params = {
        'facets': ['domain'],
        'attributesToHighlight': ['title', 'content'],
        'attributesToCrop': ['content'],
        'cropLength': 35
    }
    if domains:
        search_params['filter'] = [f'domain = "{d}"' for d in domains]

    return index.search(q, search_params)

