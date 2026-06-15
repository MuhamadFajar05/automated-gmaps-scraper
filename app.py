import os
from flask import Flask, render_template, request, jsonify, send_file
from scraper import run_scraper
import datetime

app = Flask(__name__)
RESULTS_DIR = "results"

# Ensure results directory exists
if not os.path.exists(RESULTS_DIR):
    os.makedirs(RESULTS_DIR)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/scrape', methods=['POST'])
def scrape():
    data = request.json
    query = data.get('query')
    number = int(data.get('number', 10))
    
    if not query:
        return jsonify({'success': False, 'message': 'Kata kunci tidak boleh kosong!'})
    
    # Generate filename with timestamp
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_query = "".join(x for x in query if x.isalnum() or x in " _-").strip()[:20]
    filename = f"{safe_query}_{timestamp}.xlsx"
    filepath = os.path.join(RESULTS_DIR, filename)
    
    try:
        success = run_scraper(query, number, filepath)
        if success:
            docx_filename = filename.replace('.xlsx', '.docx')
            return jsonify({
                'success': True, 
                'message': 'Data berhasil diekstrak!', 
                'filename': filename,
                'docx_filename': docx_filename
            })
        else:
            return jsonify({'success': False, 'message': 'Gagal mengambil data atau hasil tidak ditemukan.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/history', methods=['GET'])
def history():
    files = []
    for f in os.listdir(RESULTS_DIR):
        if f.endswith('.xlsx') or f.endswith('.docx'):
            filepath = os.path.join(RESULTS_DIR, f)
            size = os.path.getsize(filepath)
            ctime = os.path.getctime(filepath)
            files.append({
                'filename': f,
                'size': round(size / 1024, 2), # in KB
                'time': datetime.datetime.fromtimestamp(ctime).strftime("%Y-%m-%d %H:%M:%S")
            })
    
    # Sort by time, newest first
    files.sort(key=lambda x: x['time'], reverse=True)
    return jsonify(files)

@app.route('/download/<filename>')
def download(filename):
    filepath = os.path.join(RESULTS_DIR, filename)
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True)
    return "File tidak ditemukan", 404

if __name__ == '__main__':
    app.run(debug=False, port=5000)
