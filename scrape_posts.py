from flask import Flask, request, send_file, render_template_string
from apify_client import ApifyClient
import csv
import os

app = Flask(__name__)

HTML_FORM = '''
<h2>LinkedIn Post Scraper</h2>
<form method="post">
  Keyword: <input name="keyword" required>
  <button type="submit">Scrape</button>
</form>
<br>
<a href="/csv">Download CSV</a>
'''

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        keyword = request.form['keyword']
        client = ApifyClient("[REDACTED_APIFY_TOKEN]")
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
        return render_template_string(HTML_FORM + '<p>Scraping done! <a href="/csv">Download CSV</a></p>')
    return render_template_string(HTML_FORM)

@app.route('/csv')
def download_csv():
    csv_path = "importedposts.csv"
    if not os.path.exists(csv_path):
        return "No CSV generated yet."
    return send_file(csv_path, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, port=5000)