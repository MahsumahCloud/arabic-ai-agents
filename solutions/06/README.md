<div dir="rtl">

<p align="center"><a href="README.en.md">English</a> · <b>العربية</b></p>

# حلول تمارين الدرس 06

<img src="../../assets/mascot/thumbs-up.gif" alt="شخصية الدورة ترفع إبهامها" width="150" align="left">

## التمرين 1: أداة رابعة دون أن تلمس الخادم

الحل في [`ex1_word_count.py`](ex1_word_count.py). الأداة الجديدة ثلاثة أشياء فقط:

1. **دالة** `word_count` تستعمل فحص المدخلات نفسه في الخادم (`_text_arg`)، فتُرفض المدخلات الفارغة والطويلة برسالة عربية كما في باقي الأدوات.
2. **تعريف** بمخطط مدخلات كامل: `text` إلزامي، و`additionalProperties: false` فلا يُقبل حقل لم نعرّفه.
3. **سطر في جدول الدوال.** ثم نمرّر القائمة والجدول الجديدين إلى `handle`، فلا يتغير سطر واحد من شيفرة البروتوكول.

جرّبه بنفسك، فالملف يعمل خادماً كاملاً على stdio:

</div>
<div dir="ltr">

```bash
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}' | python solutions/06/ex1_word_count.py
```

</div>
<div dir="rtl">

## التمرين 2: خادمان بلا تصادم في الأسماء

الحل في [`ex2_two_servers.py`](ex2_two_servers.py). ثلاث نقاط:

1. **البادئة يختارها العميل، لا الخادم.** اسم الخادم في `serverInfo` يكتبه الخادم عن نفسه، ولا شيء يضمن أنه فريد أو صادق، فلا نبني عليه قراراً.
2. **الفاصل `__`** مكوّن من حرفين مسموحين في أسماء الأدوات عند الطرفين، فلا نخاطر بحرف قد يرفضه أحدهما.
3. **جدول توجيه** يحفظ لكل اسم جديد خادمَه واسمه الأصلي. واسم غير موجود في الجدول يعود خطأَ أداة يقرؤه النموذج، لا استثناءً يوقف الحلقة.

## التمرين 3: سلة مشتريات وخادم بلا حالة

لا شيفرة هنا، بل تصميم. الخادم لا يتذكر من أرسل الطلب، فالأداة الأولى تعيد **معرّفاً** صريحاً، والثانية تطلبه:

</div>
<div dir="ltr">

```json
{"name": "create_basket",
 "description": "أنشئ سلة مشتريات جديدة وأعد معرّفها basket_id. السلة تُحذف بعد 24 ساعة دون استعمال.",
 "inputSchema": {"type": "object", "additionalProperties": false}}

{"name": "add_item",
 "description": "أضف منتجاً إلى سلة موجودة. إن قال الخطأ إن السلة غير موجودة فأنشئ سلة جديدة.",
 "inputSchema": {"type": "object",
                 "properties": {"basket_id": {"type": "string"},
                                "sku": {"type": "string"},
                                "quantity": {"type": "integer", "minimum": 1}},
                 "required": ["basket_id", "sku"],
                 "additionalProperties": false}}
```

</div>
<div dir="rtl">

لاحظ ثلاثة أشياء: مدة بقاء السلة مكتوبة **في الوصف** ليراها النموذج قبل أن ينشئها، والمعرّف يجب أن يكون عشوائياً يصعب تخمينه، والسلة المنتهية تعود **خطأَ أداة** يقول ذلك صراحة، فيعرف النموذج أن عليه إنشاء سلة جديدة.

---

<p align="center"><a href="../../docs/06-mcp/README.md">العودة إلى الدرس 06</a></p>

</div>
