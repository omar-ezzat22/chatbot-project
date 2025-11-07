import sys
import subprocess
import os

print("--- 🛠️ أداة الإصلاح التلقائي للمشروع 🛠️ ---")
print(f"Current Python: {sys.executable}")

# 1. Force Update Library
print("\n1️⃣  جاري تحديث مكتبة جوجل بالقوة...")
try:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "google-generativeai"])
    print("✅ تم التحديث بنجاح!")
except Exception as e:
    print(f"❌ فشل التحديث: {e}")

# 2. Verify Version
print("\n2️⃣  التحقق من الإصدار...")
try:
    import google.generativeai as genai
    version = genai.__version__
    print(f"🔹 الإصدار الحالي هو: {version}")
    
    if version < "0.7.0":
        print("⚠️ تحذير: الإصدار لا يزال قديماً! حاول تشغيل السكربت كمسؤول.")
    else:
        print("✅ الإصدار ممتاز ومناسب للموديلات الجديدة.")
except ImportError:
    print("❌ المكتبة غير موجودة أصلاً!")

# 3. Test Connection
print("\n3️⃣  تجربة الاتصال الفعلي...")
try:
    import yaml
    # Load Config
    if os.path.exists("config.yaml"):
        with open("config.yaml", "r") as f:
            config = yaml.safe_load(f)
            api_key = config.get("gemini_api_key")
            
        if not api_key:
            print("❌ لم يتم العثور على المفتاح في config.yaml")
        else:
            genai.configure(api_key=api_key)
            print("   ... جاري الاتصال بجوجل (gemini-1.5-flash) ...")
            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content("Are you working?")
            print(f"🎉 نجاح! رد الذكاء الاصطناعي: {response.text}")
            print("\n🚀 الآن يمكنك تشغيل 'python app.py' وأنت مطمئن!")
    else:
        print("❌ ملف config.yaml غير موجود!")

except Exception as e:
    print(f"❌ حدث خطأ أثناء الاتصال: {e}")
    print("تأكد أنك متصل بالإنترنت، وأن المفتاح في config.yaml صحيح.")

input("\nاضغط Enter للخروج...")