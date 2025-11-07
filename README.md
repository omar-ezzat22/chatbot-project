Ancient Egypt Explorer - AI Chatbot 🏺

هذا مشروع تخرج عبارة عن بوت محادثة ذكي متخصص في الحضارة المصرية القديمة، يدعم المحادثة الصوتية والنصية باللغتين العربية والإنجليزية.

📋 المتطلبات (Prerequisites)

لكي يعمل المشروع بنجاح، تأكد من توفر التالي:

Python 3.8+: تأكد من تثبيت بايثون على جهازك.

مفتاح Google Gemini API: يجب وضع المفتاح في ملف config.yaml.

🚀 طريقة التشغيل (Installation & Run)

تثبيت المكتبات المطلوبة:
افتح الشاشة السوداء (Terminal) في مجلد المشروع واكتب:

pip install flask langchain-community faiss-cpu google-generativeai pyyaml pypdf langchain-text-splitters


إعداد مفتاح الذكاء الاصطناعي:

افتح ملف config.yaml.

ضع مفتاحك الخاص أمام gemini_api_key.

إعداد ملفات PDF:

تأكد من وجود مجلد باسم the pdf بجانب ملف app.py.

ضع ملفات المصادر (PDF) داخل هذا المجلد.

تشغيل التطبيق:
اكتب الأمر التالي:

python app.py


ثم افتح المتصفح على الرابط: http://127.0.0.1:5000

🔊 ملاحظة هامة بخصوص الصوت (Voice Features)

يعتمد التطبيق على أصوات النظام لقراءة الردود (Text-to-Speech).
لضمان عمل الصوت العربي بجودة عالية، يرجى التأكد من تثبيت حزمة اللغة العربية على ويندوز:

اذهب إلى Settings > Time & Language > Language.

اضغط Add a language واختر Arabic (Egypt).

تأكد من تفعيل خيار Text-to-speech أثناء التثبيت.

أعد تشغيل الجهاز.

🛠️ حل المشاكل الشائعة

مشكلة 404 Gemini: تأكد من تحديث مكتبة جوجل بالأمر:
pip install --upgrade google-generativeai

الصوت لا يعمل: تأكد من أن المتصفح (Edge/Chrome) محدث وأن صوت الجهاز غير مكتوم.

استمتع باستكشاف التاريخ! 🏛️