# Automated Google Maps Scraper 🗺️🤖

A powerful and efficient automated web scraper built with Python (Flask) and Playwright. This tool extracts comprehensive business data directly from Google Maps and exports it into clean Excel spreadsheets and beautifully formatted Word documents.

## 🌟 Key Features

* **One-Click Scraping**: Extract dozens of business listings automatically in the background.
* **Outscraper-Compatible Schema**: Extracts 65+ data points including:
  * Business Name & Address
  * Phone Number
  * Exact Coordinates (Latitude & Longitude)
  * Rating & Total Reviews
  * Operating Hours
  * Amenities & Features
* **Smart HD Photo Extraction**: Intelligently bypasses low-resolution thumbnails and reverse-engineers Google Maps CSS to extract the official cover photos in High-Definition (1600px).
* **Dual-Export System**:
  * **Excel (`.xlsx`)**: Structured data perfect for CRM importing, lead generation, and market analytics.
  * **Word (`.docx`)**: Generates presentation-ready reports featuring the extracted HD photos, pricing, and amenities.
* **Modern Web Interface**: Simple, responsive, and intuitive UI to trigger scraping tasks and manage downloaded files.

## 🛠️ Technology Stack

* **Backend**: Python, Flask
* **Automation**: Playwright
* **Data Processing**: Pandas
* **Document Generation**: python-docx
* **Frontend**: HTML5, CSS3, Vanilla JS

## 🚀 How to Run Locally

1. **Clone the repository:**
   ```bash
   git clone https://github.com/username/your-repo-name.git
   cd your-repo-name
   ```

2. **Install the dependencies:**
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

3. **Start the Flask Server:**
   ```bash
   python app.py
   ```

4. **Access the Web App:**
   Open your browser and navigate to `http://localhost:5000`

## 📝 Disclaimer
This project is for educational and portfolio purposes. Please respect Google Maps Terms of Service when scraping data.
