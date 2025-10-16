from flask import Flask, request, send_file, render_template_string
from apify_client import ApifyClient
import csv
import os

app = Flask(__name__)

APIFY_TOKEN = os.getenv("APIFY_API_TOKEN") or os.getenv("APIFY_TOKEN") or "[REDACTED_APIFY_TOKEN]"

NAV = '''
<nav style="background:#f2f2f2;padding:10px;margin-bottom:20px;">
  <a href="/posts" style="margin-right:12px">Scrape Posts</a>
  <a href="/comments">Scrape Comments</a>
</nav>
'''

POSTS_FORM = '''
<h2>LinkedIn Post Scraper</h2>
<form method="post">
  Keyword: <input name="keyword" required>
  <button type="submit">Scrape</button>
</form>
<br>
<a href="/csv/posts">Download CSV (posts)</a>
'''

COMMENTS_FORM = '''
<h2>LinkedIn Commenter Scraper</h2>
<form method="post">
  Post URLs (one per line):<br>
  <textarea name="posts" rows="5" cols="60" required></textarea><br>
  <button type="submit">Scrape</button>
</form>
<br>
<a href="/csv/comments">Download CSV (comments)</a>
'''


def extract_company(position):
    if not position:
        return "N/A"
    if "@" in position:
        return position.split("@")[1].split("|")[0].strip()
    elif " at " in position.lower():
        return position.lower().split(" at ")[1].split("|")[0].strip()
    elif "-" in position:
        return position.split("-")[1].split("|")[0].strip()
    return "N/A"


@app.route('/')
def index():
    html = NAV + '<h1>Scrape Combined</h1><p>Use the links above to go to each scraper.</p>'
    return render_template_string(html)


@app.route('/posts', methods=['GET', 'POST'])
def posts():
    if request.method == 'POST':
        keyword = request.form['keyword']
        client = ApifyClient(APIFY_TOKEN)
        run_input = {
            "keyword": keyword,
            "sort_type": "relevance",
            "limit": 5,
            "page_numbe": 1,
            "date_filter": "past-week"
        }
        run = client.actor("apimaestro/linkedin-posts-search-scraper-no-cookies").call(run_input=run_input)
        with open("importedposts.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["post_url"])
            writer.writeheader()
            for item in client.dataset(run["defaultDatasetId"]).iterate_items():
                comments = item.get("stats", {}).get("comments", 0)
                if comments < 4:
                    continue
                writer.writerow({
                    "post_url": item.get("post_url", "")
                })
        return render_template_string(NAV + POSTS_FORM + '<p>Scraping done! <a href="/csv/posts">Download CSV</a></p>')
    return render_template_string(NAV + POSTS_FORM)


@app.route('/comments', methods=['GET', 'POST'])
def comments():
    if request.method == 'POST':
        posts_raw = request.form['posts']
        posts = [p.strip() for p in posts_raw.splitlines() if p.strip()]
        client = ApifyClient(APIFY_TOKEN)
        run_input = {"posts": posts}
        run = client.actor("harvestapi/linkedin-post-comments").call(run_input=run_input)
        with open("importedcomments.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["linkedinUrl", "name", "company"])
            writer.writeheader()
            for item in client.dataset(run["defaultDatasetId"]).iterate_items():
                actor = item.get("actor", {})
                name = actor.get("name", "N/A")
                position = actor.get("position", "N/A")
                company = extract_company(position)
                linkedin_url = actor.get("linkedinUrl", "N/A")
                if name == "N/A" or company == "N/A":
                    continue
                writer.writerow({
                    "linkedinUrl": linkedin_url,
                    "name": name,
                    "company": company
                })
        return render_template_string(NAV + COMMENTS_FORM + '<p>Scraping done! <a href="/csv/comments">Download CSV</a></p>')
    return render_template_string(NAV + COMMENTS_FORM)


@app.route('/csv/posts')
def download_posts():
    csv_path = "importedposts.csv"
    if not os.path.exists(csv_path):
        return "No CSV generated yet."
    return send_file(csv_path, as_attachment=True)


@app.route('/csv/comments')
def download_comments():
    csv_path = "importedcomments.csv"
    if not os.path.exists(csv_path):
        return "No CSV generated yet."
    return send_file(csv_path, as_attachment=True)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)

