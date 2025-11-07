import os
import traceback
from flask import Flask, render_template, request, jsonify
from rag import ChatPDF

app = Flask(__name__)

# مسار مجلد الـ PDF - تأكد أن هذا المجلد موجود وفيه ملفات
# تم استخدام المسار النسبي ليعمل على أي جهاز
current_dir = os.path.dirname(os.path.abspath(__file__))
PDF_FOLDER = os.path.join(current_dir, "the pdf") 

assistant = ChatPDF()

# Index PDFs on startup
if os.path.exists(PDF_FOLDER):
    pdf_files = [f for f in os.listdir(PDF_FOLDER) if f.lower().endswith('.pdf')]
    print(f"Found {len(pdf_files)} PDF files in {PDF_FOLDER}")
    for pdf_file in pdf_files:
        try:
            assistant.upload_and_index_pdf(os.path.join(PDF_FOLDER, pdf_file))
            print(f"✅ Indexed: {pdf_file}")
        except Exception as e:
            print(f"⚠️ Error indexing {pdf_file}: {e}")
else:
    # سيطبع هذا التنبيه إذا لم يجد المجلد
    print(f"❌ ERROR: PDF folder not found at: {PDF_FOLDER}")
    print("   Please create a folder named 'the pdf' and put your files in it.")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    user_message = request.json.get("message")
    try:
        response = assistant.query_with_context(user_message, [])
    except Exception as e:
        traceback.print_exc()
        response = "The scrolls are currently unreadable (Error)."
    return jsonify({"response": response})

if __name__ == "__main__":
    app.run(debug=True)