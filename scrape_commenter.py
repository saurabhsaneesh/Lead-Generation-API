from flask import Flask, request, send_file, render_template_string
from apify_client import ApifyClient
import csv
import os

app = Flask(__name__)

HTML_FORM = '''
<h2>LinkedIn Commenter Scraper</h2>
<form method="post">
  Post URLs (one per line):<br>
  <textarea name="posts" rows="5" cols="60" required></textarea><br>
  <button type="submit">Scrape</button>
</form>
<br>
<a href="/csv">Download CSV</a>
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

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        posts_raw = request.form['posts']
        posts = [p.strip() for p in posts_raw.splitlines() if p.strip()]
        client = ApifyClient("[REDACTED_APIFY_TOKEN]")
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
        return render_template_string(HTML_FORM + '<p>Scraping done! <a href="/csv">Download CSV</a></p>')
    return render_template_string(HTML_FORM)

@app.route('/csv')
def download_csv():
    csv_path = "importedcomments.csv"
    if not os.path.exists(csv_path):
        return "No CSV generated yet."
    return send_file(csv_path, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, port=5000)

