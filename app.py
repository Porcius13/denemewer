from flask import Flask, request, render_template, redirect
from scraper import scrape_product
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.DEBUG)

products = []

@app.route("/", methods=["GET", "POST"])
def index():
    global products
    if request.method == "POST":
        url = request.form["url"]
        data = scrape_product(url)
        if data:
            products.append(data)
        return redirect("/")
    return render_template("index.html", products=products)
