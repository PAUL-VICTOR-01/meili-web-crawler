import meilisearch

# 1. Connect to your local Meilisearch instance
client = meilisearch.Client('http://localhost:7700', 'my_secret_master_key')
index = client.index('pages')

# 2. Configure searchable and filterable fields
index.update_searchable_attributes(['title', 'content', 'tags'])
index.update_filterable_attributes(['category'])

# 3. Sample data
documents = [
    {
        'id': 1,
        'title': 'How Web Crawlers Work',
        'content': 'A web crawler starts with seed URLs and follows links across the internet.',
        'category': 'engineering',
        'tags': ['crawler', 'search', 'python']
    },
    {
        'id': 2,
        'title': 'Understanding Inverted Indexes',
        'content': 'An inverted index maps every unique word to the documents where it appears.',
        'category': 'algorithms',
        'tags': ['indexing', 'data-structures']
    },
    {
        'id': 3,
        'title': 'Getting Started with FastAPI',
        'content': 'FastAPI is a modern Python web framework for building fast APIs.',
        'category': 'web-dev',
        'tags': ['python', 'api']
    }
]

# 4. Add documents to the search index
task = index.add_documents(documents)
client.wait_for_task(task.task_uid)

# 5. Test a search with a deliberate typo ("crawlr") and a filter
results = index.search('crawlr', {
    'filter': 'category = engineering',
    'attributesToHighlight': ['title', 'content']
})

for hit in results['hits']:
    print(f"Title: {hit['_formatted']['title']}")
    print(f"Snippet: {hit['_formatted']['content']}\n")
