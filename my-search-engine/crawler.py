import time
import hashlib
from collections import deque
from urllib.parse import urljoin, urlparse, urlunparse
import requests
from bs4 import BeautifulSoup
import meilisearch

# 1. Connect to Meilisearch & configure facets
client = meilisearch.Client('http://localhost:7700', 'my_secret_master_key')
index = client.index('web_pages')
index.update_searchable_attributes(['title', 'content', 'url'])
index.update_filterable_attributes(['domain'])

# 2. Multi-site crawler settings
SEEDS = [
    'https://python.org',
    'https://wikipedia.org',
    'https://ycombinator.com'
]
ALLOWED_DOMAINS = {'www.python.org', 'en.wikipedia.org', '://ycombinator.com'}
MAX_PAGES_PER_SITE = 10

def normalize_url(raw_url: str) -> str:
    """Remove #fragments, ?query params, and trailing slashes to prevent duplicates."""
    parsed = urlparse(raw_url)
    clean_path = parsed.path.rstrip('/') or '/'
    return urlunparse((parsed.scheme, parsed.netloc.lower(), clean_path, '', '', ''))

visited = set()
crawled_docs = []

for seed in SEEDS:
    frontier = deque([normalize_url(seed)])
    site_count = 0
    print(f"\n--- Crawling {seed} (max {MAX_PAGES_PER_SITE} pages) ---")

    while frontier and site_count < MAX_PAGES_PER_SITE:
        url = frontier.popleft()
        if url in visited:
            continue
        visited.add(url)

        try:
            response = requests.get(url, timeout=5, headers={'User-Agent': 'StudySearchBot/1.0'})
            if response.status_code != 200 or 'text/html' not in response.headers.get('Content-Type', ''):
                continue

            soup = BeautifulSoup(response.text, 'html.parser')
            title = soup.title.string.strip() if soup.title and soup.title.string else url

            for tag in soup(['script', 'style', 'nav', 'footer']):
                tag.decompose()
            content = ' '.join(soup.get_text(separator=' ').split())

            doc_id = hashlib.md5(url.encode('utf-8')).hexdigest()
            domain = urlparse(url).netloc.lower()

            crawled_docs.append({
                'id': doc_id,
                'title': title,
                'url': url,
                'domain': domain,
                'content': content[:5000]
            })
            site_count += 1
            print(f"[{site_count}/{MAX_PAGES_PER_SITE}] {title}")

            # Harvest & normalize outbound links within allowed domains
            for link in soup.find_all('a', href=True):
                next_url = normalize_url(urljoin(url, link['href']))
                if urlparse(next_url).netloc in ALLOWED_DOMAINS and next_url not in visited:
                    frontier.append(next_url)

            time.sleep(0.5)

        except Exception as e:
            print(f"Skipping {url}: {e}")

# 3. Clear old index and push fresh multi-site pages
print(f"\nIndexing {len(crawled_docs)} unique pages into Meilisearch...")
index.delete_all_documents()
task = index.add_documents(crawled_docs)
client.wait_for_task(task.task_uid)
print("Done! All 3 sites are indexed without duplicates.")
