# عدي — وكيل شخصي على طراز Hermes

وكيل عربي صغير مبني من ملفات صاحبه: يعرف مشاريعه وقواعده، يتكلم باللهجة
الفراتية السورية، ويتعلّم مهارات جديدة من شغله ويعيد استعمالها.

## القطع الخمس

| القطعة | أين |
|---|---|
| العقل | أي نموذج متوافق مع OpenAI عبر متغيرات البيئة |
| الأدوات | قراءة/بحث الملفات، حفظ ملاحظات ومهارات (`agent.py`) |
| الذاكرة | `memory.json` (ملاحظات + سجل محادثات) |
| حلقة التعلّم | ملفات Markdown في `skills/` تُقرأ في كل تشغيل |
| البوابة | واجهة سطر أوامر؛ لفّها بتيليغرام أو موقع كما تشاء |

يعمل أيضًا دون مفتاح نموذج: يجيب من قاعدة المعرفة المحلية في `knowledge/`.

## التشغيل

```bash
python3 agent.py                 # محادثة تفاعلية
python3 agent.py "شنو مشاريعي؟"   # سؤال واحد
python3 agent.py --skills        # قائمة المهارات
python3 agent.py --remember "ملاحظة مهمة"
python3 agent.py --learn "اسم المهارة" "خطواتها..."
```

لربط نموذج (اختياري):

```bash
export ADI_API_KEY="مفتاحك"        # لا ترفعه إلى GitHub أبدًا
export ADI_BASE_URL="https://api.openai.com/v1"
export ADI_MODEL="gpt-4o-mini"
python3 agent.py
```

## التخصيص

- أضف ملفاتك (`.md` أو `.txt`) إلى `knowledge/` فيقرأها الوكيل.
- أضف مهاراتك إلى `skills/` بصيغة Markdown.
- عدّل شخصية الوكيل وحدوده في `SYSTEM_PROMPT` داخل `agent.py`.

## النشر على GitHub

```bash
git init
git add .
git commit -m "Adi agent: Hermes-style personal agent from my files"
git branch -M main
git remote add origin https://github.com/USERNAME/adi-agent.git
git push -u origin main
```

`memory.json` و`.env` مستثنيان في `.gitignore` حتى لا تُنشر ذاكرتك
الخاصة ولا مفاتيحك.

## الاختبارات

```bash
python3 -m unittest discover -s tests
```

رخصة MIT.
